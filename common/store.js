/**
 * 轻量全局状态（reactive + 本地缓存，不引 pinia）
 *
 * 五份数据：
 *   cart      已选菜篮 [{ recipeId, name, img, serves, time, difficulty }]（可放多道菜）
 *   orders    订单 [{ id, items[], dishCount, totalServes, status, createdAt }]
 *   favorites 收藏的菜谱 id
 *   cooked    做过的记录 [{ id, ts }]
 *   shopping  买菜清单 [{ key, name, unit, amount, checked, from[] }]
 *
 * 下单流程与点外卖一致：
 *   点「＋」选份数 → 进 cart（多个菜可混装）→ 确认页可改份数/删菜 → 提交 → 生成 1 个订单（含多道菜）
 *   提交时把每道菜的食材按各自份数并入买菜清单，按「食材+单位」跨菜合并。
 */
import { reactive } from 'vue'
import { findRecipe } from './data.js'
import { cloudEnabled, fetchUserData, pushUserData, checkName, claimName, releaseName } from './cloud.js'

const KEY = 'TODAY_EAT_V4' // v3：订单改为多菜结构，换 key 避免旧数据错位
const FIELDS = ['cart', 'orders', 'favorites', 'learned', 'shopping']

export const store = reactive({
  inited: false,
  nickname: '', // 用户名，空 = 还没设置（头像固定，不开放上传）
  cart: [],
  orders: [],
  favorites: [],
  learned: [], // 我学会的菜 [{ id, ts }]：手动标记，不代表做过
  shopping: []
})

/** 当前状态快照 —— 本地缓存与云端共用同一份结构 */
function snapshot() {
  const data = { nickname: store.nickname }
  FIELDS.forEach((k) => {
    data[k] = store[k]
  })
  return data
}

/* ---------------- 持久化 ---------------- */
export function persist() {
  try {
    uni.setStorageSync(KEY, snapshot())
  } catch (e) {
    console.warn('[今天吃什么] 缓存写入失败', e)
  }
  scheduleSync()
}

/** 只写本地、不触发云端推送（用于「从云端拉下来」的场景，避免回声） */
function persistLocalOnly() {
  try {
    uni.setStorageSync(KEY, snapshot())
  } catch (e) {
    console.warn('[今天吃什么] 缓存写入失败', e)
  }
}

/* ---------------- 云端同步 ---------------- */
let syncTimer = null
let syncBusy = false

/** 800ms 防抖：连续操作只推最后一次，避免把数据库调用次数打爆 */
function scheduleSync() {
  if (!cloudEnabled()) return
  clearTimeout(syncTimer)
  syncTimer = setTimeout(() => {
    if (syncBusy) {
      scheduleSync()
      return
    }
    syncBusy = true
    pushUserData(snapshot()).then(() => {
      syncBusy = false
    })
  }, 800)
}

/** 按某个键做并集：本地优先，只把云端多出来的补进来 */
function mergeBy(localArr, cloudArr, keyOf) {
  if (!Array.isArray(cloudArr) || !cloudArr.length) return localArr
  const seen = new Set(localArr.map(keyOf))
  const extra = cloudArr.filter((x) => x && !seen.has(keyOf(x)))
  return extra.length ? localArr.concat(extra) : localArr
}

/**
 * 与云端对齐。App 启动后异步调用，不阻塞首屏。
 *
 * 保守策略，只补全不覆盖：
 *   1. 云端没有记录  → 把本地推上去（老用户首次上云）
 *   2. 本地全空      → 用云端全量（换了台手机）
 *   3. 两边都有      → 按 id 并集补进本地，本地优先（不会冲掉正在编辑的购物车）
 */
export async function syncFromCloud() {
  if (!cloudEnabled()) return
  const cloud = await fetchUserData()

  if (!cloud) {
    // 云端还是空的：把本地现有数据推上去
    const hasLocal =
      store.nickname ||
      store.favorites.length ||
      store.learned.length ||
      store.orders.length ||
      store.cart.length ||
      store.shopping.length
    if (hasLocal) pushUserData(snapshot())
    return
  }

  const localEmpty =
    !store.favorites.length &&
    !store.learned.length &&
    !store.orders.length &&
    !store.cart.length &&
    !store.shopping.length

  // 情况 2：新设备，直接用云端
  if (localEmpty) {
    if (typeof cloud.nickname === 'string') store.nickname = cloud.nickname
    FIELDS.forEach((k) => {
      if (Array.isArray(cloud[k])) store[k] = cloud[k]
    })
    persistLocalOnly()
    return
  }

  // 情况 3：两边都有，补全差异
  let changed = false
  if (!store.nickname && typeof cloud.nickname === 'string' && cloud.nickname) {
    store.nickname = cloud.nickname
    changed = true
  }

  const before = JSON.stringify([store.favorites, store.learned, store.orders, store.cart, store.shopping])
  store.favorites = mergeBy(store.favorites, cloud.favorites, (x) => x)
  store.learned = mergeBy(store.learned, cloud.learned, (x) => x.id)
  store.orders = mergeBy(store.orders, cloud.orders, (x) => x.id)
  store.cart = mergeBy(store.cart, cloud.cart, (x) => x.recipeId)
  store.shopping = mergeBy(store.shopping, cloud.shopping, (x) => x.key)
  const after = JSON.stringify([store.favorites, store.learned, store.orders, store.cart, store.shopping])

  if (changed || before !== after) persist()
}

export function hydrate() {
  try {
    const data = uni.getStorageSync(KEY)
    if (data && typeof data === 'object') {
      if (typeof data.nickname === 'string') store.nickname = data.nickname
      FIELDS.forEach((k) => {
        if (Array.isArray(data[k])) store[k] = data[k]
      })
    }
  } catch (e) {
    console.warn('[今天吃什么] 缓存读取失败', e)
  }
  store.inited = true
}

/* ---------------- 清空我的数据 ---------------- */
/**
 * 清空我的数据：订单 / 收藏 / 我学会的菜 / 已选 / 买菜清单。
 *
 * 为什么要保留昵称：昵称已经写进 usernames 集合占了位，
 * 清空本地昵称反而会让「名字被占着但自己用不了」，没有意义。
 *
 * 云端会一起清：persist() 触发 800ms 防抖推送，整份快照覆盖云端文档。
 */
export function clearAllData() {
  store.cart = []
  store.orders = []
  store.favorites = []
  store.learned = []
  store.shopping = []
  persist()
}

/* ---------------- 用户名 ---------------- */
/**
 * 设置用户名（带唯一性校验）。头像固定，不开放上传。
 *
 * 流程：查重 → 抢占 → 释放旧名 → 写本地
 *   - 先占新名再放旧名：中间态不会让名字被别人抢走
 *   - usernames 集合没建时 checkName 返回 null，自动跳过校验（功能可用但不保证唯一）
 *
 * @returns {Promise<{ok:boolean, name:string, reason?:string}>}
 */
export async function setNickname(name) {
  const v = String(name || '')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 12)

  if (!v) return { ok: false, name: '', reason: 'empty' }
  if (v === store.nickname) return { ok: true, name: v }

  const oldName = store.nickname

  // 1. 云端查重
  const available = await checkName(v)
  if (available === false) return { ok: false, name: v, reason: 'taken' }

  // 2. 抢名 + 释放旧名（available 为 null 时说明云端不可用，跳过）
  if (available === true) {
    const claimed = await claimName(v)
    if (!claimed) return { ok: false, name: v, reason: 'taken' }
    if (oldName && oldName !== v) await releaseName(oldName)
  }

  // 3. 落到本地
  store.nickname = v
  persist()
  return { ok: true, name: v }
}

/* ---------------- 已选菜篮（购物车） ---------------- */
/** 加入已选：同一道菜再次加入时份数累加 */
export function addToCart(recipe, serves = 1) {
  if (!recipe) return
  const hit = store.cart.find((c) => c.recipeId === recipe.id)
  if (hit) {
    hit.serves = Math.min(hit.serves + serves, 12)
  } else {
    store.cart.push({
      recipeId: recipe.id,
      name: recipe.name,
      img: recipe.img,
      // 快照带上本地兜底图，云端图哪天 403 了，购物车缩略图不至于变白块
      imgFallback: recipe.imgFallback,
      serves,
      time: recipe.time,
      difficulty: recipe.difficulty
    })
  }
  persist()
}

export function changeCartServes(recipeId, delta) {
  const hit = store.cart.find((c) => c.recipeId === recipeId)
  if (!hit) return
  const next = hit.serves + delta
  if (next <= 0) {
    removeFromCart(recipeId)
    return
  }
  hit.serves = Math.min(next, 12)
  persist()
}

export function removeFromCart(recipeId) {
  const i = store.cart.findIndex((c) => c.recipeId === recipeId)
  if (i > -1) store.cart.splice(i, 1)
  persist()
}

export function clearCart() {
  store.cart = []
  persist()
}

/** 已选几道菜 */
export function cartDishCount() {
  return store.cart.length
}

/** 已选总份数 */
export function cartServeCount() {
  return store.cart.reduce((s, c) => s + c.serves, 0)
}

/** 预计需要的最长时间（并行不了，按最长的一道算） */
export function cartMaxTime() {
  return store.cart.reduce((m, c) => Math.max(m, c.time || 0), 0)
}

/* ---------------- 收藏 ---------------- */
export function isFavorite(id) {
  return store.favorites.indexOf(id) > -1
}

export function toggleFavorite(id) {
  const i = store.favorites.indexOf(id)
  if (i > -1) {
    store.favorites.splice(i, 1)
  } else {
    store.favorites.unshift(id)
  }
  persist()
  return i === -1
}

export function favoriteList() {
  return store.favorites.map((id) => findRecipe(id)).filter(Boolean)
}

/* ---------------- 我学会的菜 ---------------- */
export function isLearned(id) {
  return store.learned.some((c) => c.id === id)
}

/** 标记「我学会做这道菜」（重复标记只更新时间） */
export function markLearned(id) {
  const hit = store.learned.find((c) => c.id === id)
  if (hit) {
    hit.ts = Date.now()
    store.learned.splice(store.learned.indexOf(hit), 1)
    store.learned.unshift(hit)
  } else {
    store.learned.unshift({ id, ts: Date.now() })
  }
  persist()
}

export function unmarkLearned(id) {
  const i = store.learned.findIndex((c) => c.id === id)
  if (i > -1) store.learned.splice(i, 1)
  persist()
}

/** 切换学会状态，返回切换后是否已学会 */
export function toggleLearned(id) {
  if (isLearned(id)) {
    unmarkLearned(id)
    return false
  }
  markLearned(id)
  return true
}

export function learnedList() {
  return store.learned
    .map((c) => {
      const r = findRecipe(c.id)
      return r ? Object.assign({}, r, { learnedAt: c.ts }) : null
    })
    .filter(Boolean)
}

export function learnedCount() {
  return store.learned.length
}

/* ---------------- 买菜清单 ---------------- */
function mergeIngredient(name, unit, amount, fromName) {
  const key = name + '|' + unit
  const hit = store.shopping.find((s) => s.key === key)
  if (hit) {
    hit.amount = Math.round((hit.amount + amount) * 10) / 10
    if (fromName && hit.from.indexOf(fromName) === -1) hit.from.push(fromName)
  } else {
    store.shopping.push({
      key,
      name,
      unit,
      amount: Math.round(amount * 10) / 10,
      checked: false,
      from: fromName ? [fromName] : []
    })
  }
}

/** 把一道菜的全部食材按份数加入清单，返回加入的食材条数 */
export function addRecipeToList(recipe, serves = 1) {
  if (!recipe) return 0
  recipe.ingredients.forEach((ing) => {
    mergeIngredient(ing.n, ing.u, ing.a * serves, recipe.name)
  })
  persist()
  return recipe.ingredients.length
}

export function addIngredientToList(ing, serves = 1, fromName = '') {
  mergeIngredient(ing.n, ing.u, ing.a * serves, fromName)
  persist()
}

/**
 * 反向操作：把一道菜的食材从买菜清单里扣掉（做完了 / 删订单时调用）
 * 只处理「由这道菜带进来的」食材（from 里包含菜名），避免误删手动加的
 */
export function subtractRecipeFromList(recipe, serves = 1) {
  if (!recipe) return
  recipe.ingredients.forEach((ing) => {
    const key = ing.n + '|' + ing.u
    const hit = store.shopping.find((s) => s.key === key)
    if (!hit) return
    const idx = hit.from.indexOf(recipe.name)
    if (idx === -1) return // 不是这道菜带来的，跳过
    hit.from.splice(idx, 1)
    hit.amount = Math.round((hit.amount - ing.a * serves) * 10) / 10
    // 扣到 0 或已经没有菜引用它了，整条移除
    if (hit.amount <= 0.05 || hit.from.length === 0) {
      const i = store.shopping.indexOf(hit)
      if (i > -1) store.shopping.splice(i, 1)
    }
  })
  persist()
}

export function toggleShoppingChecked(key) {
  const hit = store.shopping.find((s) => s.key === key)
  if (hit) {
    hit.checked = !hit.checked
    persist()
  }
}

export function removeShopping(key) {
  const i = store.shopping.findIndex((s) => s.key === key)
  if (i > -1) store.shopping.splice(i, 1)
  persist()
}

export function removeChecked() {
  store.shopping = store.shopping.filter((s) => !s.checked)
  persist()
}

export function clearShopping() {
  store.shopping = []
  persist()
}

export function shoppingCount() {
  return store.shopping.length
}

export function shoppingCheckedCount() {
  return store.shopping.filter((s) => s.checked).length
}

/* ---------------- 订单（一单可含多道菜） ---------------- */
export const ORDER_STATUS = {
  todo: { text: '待买菜', color: '#C9502A' },
  ready: { text: '食材已备齐', color: '#E2603A' },
  done: { text: '已完成', color: '#9C9189' }
}

/** 提交订单：把已选的多道菜合并成 1 个订单，同时食材按各自份数并入买菜清单 */
export function createOrder() {
  if (!store.cart.length) return null
  const items = store.cart.map((c) => ({
    recipeId: c.recipeId,
    name: c.name,
    img: c.img,
    imgFallback: c.imgFallback,
    serves: c.serves,
    time: c.time,
    difficulty: c.difficulty
  }))
  const order = {
    id: 'o' + Date.now() + Math.floor(Math.random() * 1000),
    createdAt: Date.now(),
    status: 'todo',
    items,
    dishCount: items.length,
    totalServes: items.reduce((s, i) => s + i.serves, 0)
  }
  store.orders.unshift(order)
  // 食材按每道菜各自的份数并入清单，跨菜自动合并
  items.forEach((it) => {
    const r = findRecipe(it.recipeId)
    if (r) addRecipeToList(r, it.serves)
  })
  store.cart = []
  persist()
  return order
}

export function orderList() {
  return store.orders
}

export function findOrder(id) {
  return store.orders.find((o) => o.id === id) || null
}

export function setOrderStatus(id, status) {
  const o = findOrder(id)
  if (!o || !ORDER_STATUS[status]) return
  const wasDone = o.status === 'done'
  o.status = status
  // 标记「已完成」时：把这单带来的食材从买菜清单回收（「学会」由用户自己在菜谱页标记）
  if (status === 'done' && !wasDone) {
    o.items.forEach((it) => {
      const r = findRecipe(it.recipeId)
      if (r) subtractRecipeFromList(r, it.serves)
    })
    persist()
  }
}

export function removeOrder(id) {
  const i = store.orders.findIndex((o) => o.id === id)
  if (i === -1) return
  const o = store.orders[i]
  // 未完成的单：食材还在清单里，删单要一起回收；已完成的单在完成时已回收过，避免重复扣
  if (o.status !== 'done') {
    o.items.forEach((it) => {
      const r = findRecipe(it.recipeId)
      if (r) subtractRecipeFromList(r, it.serves)
    })
  }
  store.orders.splice(i, 1)
  persist()
}

/** 再来一次：把订单里的所有菜重新放进已选 */
export function reorder(order) {
  if (!order || !order.items) return 0
  order.items.forEach((it) => {
    const r = findRecipe(it.recipeId)
    if (r) {
      const exist = store.cart.find((c) => c.recipeId === it.recipeId)
      if (exist) {
        exist.serves = Math.min(exist.serves + it.serves, 12)
      } else {
        store.cart.push({
          recipeId: r.id,
          name: r.name,
          img: r.img,
          serves: it.serves,
          time: r.time,
          difficulty: r.difficulty
        })
      }
    }
  })
  persist()
  return order.items.length
}

export function orderCount() {
  return store.orders.length
}

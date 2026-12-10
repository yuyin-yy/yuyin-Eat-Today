/**
 * 菜谱数据聚合层
 *
 * 60 道菜谱按分类拆在 common/recipes/ 下，一个分类一个文件，方便继续加菜：
 *   meat.js 荤菜 12 · veg.js 素菜 11 · fish.js 水产 9 · soup.js 汤粥 9
 *   staple.js 主食 8 · breakfast.js 早餐 5 · dessert.js 甜品饮品 6
 *
 * 60 道菜全部带真实菜品照片，内容抓自 HowToCook 中文站并按本项目结构重排。
 * 重新生成：python tools/build_recipes.py（改名单/解析规则都改这个脚本）
 *
 * 加菜只需往对应文件里加一条，不用改 cid / img（这里统一注入）：
 *   { id, name, desc, difficulty:1-5, time:分钟, kcal, tags:[],
 *     ingredients: [{ n, a, u, main? }],   // a 为「1 人份」用量
 *     steps: [{ t, timer? }],              // timer 单位秒
 *     tips: [] }
 *
 * 内容形态参考开源项目 HowToCook《程序员做饭指南》（Unlicense 公共领域），
 * 全部量化到克 / 毫升 / 分钟，不写「适量」「少许」。
 */
import meat from './recipes/meat.js'
import veg from './recipes/veg.js'
import fish from './recipes/fish.js'
import soup from './recipes/soup.js'
import staple from './recipes/staple.js'
import breakfast from './recipes/breakfast.js'
import dessert from './recipes/dessert.js'
import { CONFIG } from './config.js'
import { IMAGE_MAP } from './image-map.js'

const IMG = '/static/img/'
// 分类插画兜底：某道菜还没有真实照片时用它，保证列表永远不出现破图
const FALLBACK = IMG

/**
 * 云端前缀归一化：末尾没斜杠就补一个
 * 少了这一步会拼出 `…/recipesb01.jpg` 这种死链，而且 404 不报错，只白图
 */
const REMOTE_BASE = (function () {
  const b = String(CONFIG.imageBase || '').trim()
  if (!b) return ''
  return b.charAt(b.length - 1) === '/' ? b : b + '/'
})()

const GROUPS = [
  { id: 'c1', name: '荤菜', img: 'food-meat', list: meat },
  { id: 'c2', name: '素菜', img: 'food-veg', list: veg },
  { id: 'c3', name: '水产', img: 'food-fish', list: fish },
  { id: 'c4', name: '汤粥', img: 'food-soup', list: soup },
  { id: 'c5', name: '主食', img: 'food-staple', list: staple },
  { id: 'c6', name: '早餐', img: 'food-breakfast', list: breakfast },
  { id: 'c7', name: '甜品饮品', img: 'food-dessert', list: dessert }
]

export const CATEGORIES = GROUPS.map((g) => ({ id: g.id, name: g.name }))

/**
 * 全量菜谱：自动补上 cid 与图片地址
 *
 * 三种模式（见 config.js）：
 *   imageMode 'local' + 没有 imageBase   → 全本地图
 *   imageMode 'local' + 有 imageBase     → 本地有图就本地，没有才云端（混合，当前档位）
 *   imageMode 'cloud'                    → 一律云端，失败时页面回退 imgFallback
 *
 * imgFallback 永远指向本地文件，配合 common/img.js 的 @error 兜底，避免裂图/白块。
 */
export const RECIPES = GROUPS.reduce((acc, g) => {
  const list = g.list.map((r) => {
    const hasLocal = !!IMAGE_MAP[r.id]
    const local = hasLocal ? IMAGE_MAP[r.id] : FALLBACK + g.img + '.png'
    const remote = REMOTE_BASE ? REMOTE_BASE + r.id + CONFIG.imageExt : ''

    let img = local
    if (remote) {
      img = CONFIG.imageMode === 'cloud' ? remote : (hasLocal ? local : remote)
    }

    return Object.assign({}, r, {
      cid: g.id,
      img,
      imgFallback: local
    })
  })
  return acc.concat(list)
}, [])

/* ---------------- 工具方法 ---------------- */

export function findRecipe(id) {
  return RECIPES.find((r) => r.id === id) || null
}

export function byCategory(cid) {
  return RECIPES.filter((r) => r.cid === cid)
}

/** 菜名 / 食材 / 标签 模糊匹配（食材反查的核心） */
export function searchRecipes(keyword) {
  const k = (keyword || '').trim().toLowerCase()
  if (!k) return RECIPES
  return RECIPES.filter((r) => {
    if (r.name.toLowerCase().indexOf(k) > -1) return true
    if (r.tags.join(',').toLowerCase().indexOf(k) > -1) return true
    return r.ingredients.some((i) => i.n.toLowerCase().indexOf(k) > -1)
  })
}

/** 随机一道（可排除当前这道，避免连着抽到同一道） */
export function randomRecipe(excludeId) {
  const pool = excludeId ? RECIPES.filter((r) => r.id !== excludeId) : RECIPES
  return pool[Math.floor(Math.random() * pool.length)]
}

/** 难度星级，如 '★★☆☆☆' */
export function stars(n) {
  const v = Math.max(1, Math.min(5, n || 1))
  return '★'.repeat(v) + '☆'.repeat(5 - v)
}

/** 难度文案 */
export function difficultyText(n) {
  return ['', '很简单', '简单', '有点挑战', '需要经验', '大厨级'][Math.max(1, Math.min(5, n || 1))]
}

/** 首页 banner */
export const BANNERS = [
  { id: 'b1', img: IMG + 'banner-cook-1.png', title: '今天吃什么？', sub: '摇一道菜，别再纠结', link: 'random' },
  { id: 'b2', img: IMG + 'banner-cook-2.png', title: '冰箱有啥就做啥', sub: '输入食材，反查能做的菜', link: 'search' }
]

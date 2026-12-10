/**
 * 微信云开发封装（极薄一层）
 *
 * 三个设计约束：
 *   1. **不 import store.js** —— 避免循环依赖。本模块只提供纯数据读写，由 store.js 单向调用它
 *   2. **没填 cloudEnv / 非小程序端 / SDK 不存在 → 全部方法静默返回 null**
 *      也就是：不配云环境时整套逻辑自动降级为纯本地，和现在完全一样，不会崩
 *   3. **只有一个集合 user_data，一个用户一条**，靠 _openid 自动隔离，不需要写任何鉴权
 *
 * 不在本模块做的事（故意的）：
 *   - 不调 wx.login、不换 code、不管 token —— 云开发 SDK 会自己带身份
 *   - 不写云函数 —— 前端直连数据库 + 「仅创建者可读写」权限足够
 */
import { CONFIG } from './config.js'

const COLLECTION = 'user_data'
const NAME_COLLECTION = 'usernames'   // 昵称占用表：_id 就是昵称，天然唯一
const SCHEMA_VERSION = 5

let ready = false
let db = null
let docId = null      // 当前用户那条文档的 _id，缓存住避免每次先查再改
let inflight = null   // 并发去重：App 启动时多处调用只发一次请求

/** 云开发是否可用：环境 ID 已填 + 小程序端 + SDK 存在 */
export function cloudEnabled() {
  let ok = false
  // #ifdef MP-WEIXIN
  ok = !!(CONFIG.cloudEnv && typeof wx !== 'undefined' && wx.cloud)
  // #endif
  return ok
}

/**
 * 初始化云环境。可重复调用，只会真正执行一次。
 * @returns {boolean} 是否可用
 */
export function initCloud() {
  if (ready) return true
  if (!cloudEnabled()) return false
  // #ifdef MP-WEIXIN
  try {
    wx.cloud.init({
      env: CONFIG.cloudEnv,
      traceUser: true
    })
    db = wx.cloud.database()
    ready = true
  } catch (e) {
    console.warn('[云开发] 初始化失败，降级为本地模式', e)
  }
  // #endif
  return ready
}

/**
 * 读当前用户的数据。没有记录时返回 null（不代表失败）。
 * @returns {Promise<Object|null>}
 */
export function fetchUserData() {
  if (!initCloud()) return Promise.resolve(null)
  if (inflight) return inflight

  inflight = db.collection(COLLECTION).get().then(
    (res) => {
      inflight = null
      const list = (res && res.data) || []
      if (!list.length) return null
      docId = list[0]._id
      return list[0]
    },
    (e) => {
      inflight = null
      console.warn('[云开发] 读取失败', e)
      return null
    }
  )
  return inflight
}

/**
 * 写当前用户的数据。有记录就 update，没有就 add。
 * 注意：不要往 data 里放 _openid，系统字段由云开发自动注入。
 * @returns {Promise<boolean>} 是否成功
 */
export function pushUserData(payload) {
  if (!initCloud()) return Promise.resolve(false)

  const data = Object.assign({}, payload, {
    schemaVersion: SCHEMA_VERSION,
    updatedAt: Date.now()
  })

  if (docId) {
    return db.collection(COLLECTION).doc(docId).update({ data }).then(
      () => true,
      (e) => {
        // 文档可能被用户手动删了，清掉缓存下次重建
        console.warn('[云开发] 更新失败', e)
        docId = null
        return false
      }
    )
  }

  return db.collection(COLLECTION).add({ data }).then(
    (res) => {
      docId = res._id
      return true
    },
    (e) => {
      console.warn('[云开发] 新建失败', e)
      return false
    }
  )
}

/** 云环境是否已真正连通（给界面判断文案用） */
export function cloudReady() {
  return ready
}

/* ---------------- 用户名唯一性 ---------------- */
/**
 * 昵称占用表设计（第二个集合 usernames）：
 *   { _id: '小王', _openid: '自动', createdAt: 时间戳 }
 *   —— 把昵称当作主键，重复插入必然失败，等于数据库层面替你保证了唯一
 *
 * 为什么不能只用 user_data 查重：
 *   它权限是「仅创建者可读写」，前端读不到别人的文档，永远查不出重名。
 *   所以必须有一个「所有用户可读」的集合来充当名字池。
 *
 * 降级：usernames 集合不存在时，下面三个方法返回 null，界面走「不校验」分支，
 *      功能照常可用，只是不保证唯一。
 */

/** 昵称是否可用：true=可用 / false=已被占用 / null=无法判断（未建集合等） */
export function checkName(name) {
  if (!initCloud() || !name) return Promise.resolve(null)
  return db.collection(NAME_COLLECTION).where({ _id: name }).get().then(
    (res) => {
      const list = (res && res.data) || []
      return list.length === 0
    },
    (e) => {
      console.warn('[云开发] 昵称查重失败（可能还没建 usernames 集合）', e)
      return null
    }
  )
}

/** 占用昵称。_id 冲突说明被别人抢先了，返回 false */
export function claimName(name) {
  if (!initCloud() || !name) return Promise.resolve(false)
  return db.collection(NAME_COLLECTION).add({
    data: { _id: name, createdAt: Date.now() }
  }).then(
    () => true,
    (e) => {
      console.warn('[云开发] 昵称占用失败（可能刚被别人抢了）', e)
      return false
    }
  )
}

/** 释放自己占用的昵称。权限「仅创建者可写」保证删不到别人的 */
export function releaseName(name) {
  if (!initCloud() || !name) return Promise.resolve(false)
  return db.collection(NAME_COLLECTION).where({ _id: name }).remove().then(
    () => true,
    (e) => {
      console.warn('[云开发] 昵称释放失败', e)
      return false
    }
  )
}

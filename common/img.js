/**
 * 图片兜底（全站统一）
 *
 * 为什么要单独一个文件：
 *   原来只有一个页面级兜底（菜谱列表 + 详情头图），一上云存储以后，
 *   购物车、订单、我的页那几个小缩略图就是裸奔 —— 云端 403/404 时是一块白，
 *   而且没有任何提示。这里收成一个全局的失败表，任何页面调用同样的两个方法就行。
 *
 * 用法（三步）：
 *   <image :src="imgOf(it)" @error="onImgErr(it)" />
 *   import { imgOf, onImgErr } from '@/common/img.js'
 *   —— 完事，不需要每个页面各自维护一份 failed 表
 *
 * 兜底顺序：条目自带的 imgFallback → 菜谱数据里的 imgFallback → 原图不变
 *   为什么要有第二档：购物车/订单里的条目是「下单那一刻的快照」，
 *   老数据（v15 之前的缓存）里没有 imgFallback 字段，靠 id 回菜谱数据里补。
 *
 * 关键前提：imgFallback 永远指向本地文件（见 data.js），所以兜底永远不会二次失败。
 */
import { reactive } from 'vue'
import { findRecipe } from './data.js'

/** 已失败的 key 集合（响应式，改了会自动重渲染） */
const failed = reactive({})

/** 统一取 key：菜谱条目用 id，购物车/订单条目用 recipeId */
function keyOf(item) {
  if (!item) return ''
  return item.id || item.recipeId || ''
}

/** 找这张图的本地兜底 */
function fallbackOf(item) {
  if (!item) return ''
  if (item.imgFallback) return item.imgFallback
  const r = findRecipe(keyOf(item))
  return r ? r.imgFallback : ''
}

/**
 * 该用哪个 src
 * @param {object} item 含 img（必需）、imgFallback / id / recipeId（可选）
 */
export function imgOf(item) {
  if (!item) return ''
  const k = keyOf(item)
  if (!k || !failed[k]) return item.img
  return fallbackOf(item) || item.img
}

/**
 * 挂到 <image @error> 上
 * 已经在用本地图（img === imgFallback）时直接返回，避免无意义的状态变更
 */
export function onImgErr(item) {
  const k = keyOf(item)
  if (!k || !item.img) return
  const fb = fallbackOf(item)
  if (!fb || fb === item.img) return
  failed[k] = true
}

/** 手动重置（调试用：改过 config 想不重启就重试） */
export function resetImgFallback() {
  Object.keys(failed).forEach((k) => {
    delete failed[k]
  })
}

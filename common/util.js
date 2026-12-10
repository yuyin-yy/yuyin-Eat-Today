/** 通用工具 */

export function statusBarH() {
  try {
    const info = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
    return info.statusBarHeight || 20
  } catch (e) {
    return 20
  }
}

function pad(n) {
  return n < 10 ? '0' + n : String(n)
}

/** 时间戳 → 2026-11-01 15:30 */
export function fmtTime(ts) {
  const d = new Date(ts)
  return (
    d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) +
    ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes())
  )
}

/** 时间戳 → 11-01 */
export function fmtDate(ts) {
  const d = new Date(ts)
  return pad(d.getMonth() + 1) + '-' + pad(d.getDate())
}

/** 用量展示：整数不带小数，小数保留一位（1.5 → 1.5，600 → 600） */
export function fmtAmount(v) {
  const n = Math.round((Number(v) || 0) * 10) / 10
  return Number.isInteger(n) ? String(n) : n.toFixed(1)
}

/** 秒 → mm:ss */
export function fmtClock(sec) {
  const s = Math.max(0, Math.round(sec))
  return pad(Math.floor(s / 60)) + ':' + pad(s % 60)
}

export function toast(title, icon = 'none') {
  uni.showToast({ title, icon, duration: 1600 })
}

export function vibrate() {
  try {
    uni.vibrateShort({ type: 'light' })
  } catch (e) {
    /* 部分机型不支持，忽略 */
  }
}

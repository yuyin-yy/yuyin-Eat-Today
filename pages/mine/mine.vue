<template>
  <view class="page">
    <!-- 头部 -->
    <view class="header">
      <view :style="{ height: statusBarHeight + 'px' }"></view>
      <view class="nav">
        <text class="nav-title">我的厨房</text>
      </view>

      <view class="user">
        <image class="avatar" src="/static/img/avatar.jpg" mode="aspectFill" />
        <view class="user-main" @click="editName">
          <view class="user-name-row">
            <text class="user-name" :class="{ empty: !store.nickname }">{{ displayName }}</text>
            <text class="name-edit">✎</text>
          </view>
          <text class="user-sub">{{ syncHint }}</text>
          <text v-if="nameTip" class="name-tip" :class="nameTipType">{{ nameTip }}</text>
        </view>
      </view>

      <view class="header-deco"></view>
    </view>

    <!-- 统计 -->
    <view class="stats">
      <view class="stat" @click="goOrders">
        <text class="stat-num">{{ orderCount }}</text>
        <text class="stat-label">订单</text>
      </view>
      <view class="stat" @click="goFavorites">
        <text class="stat-num">{{ favCount }}</text>
        <text class="stat-label">收藏</text>
      </view>
      <view class="stat" @click="goLearned">
        <text class="stat-num">{{ learnedCount }}</text>
        <text class="stat-label">学会</text>
      </view>
    </view>

    <!-- 本次订单：只预览一行 -->
    <view class="card">
      <view class="card-head">
        <text class="card-title">本次订单</text>
        <text class="card-more" @click="goOrders">全部 ›</text>
      </view>

      <view v-if="!latestOrder" class="mini-empty">
        <text class="mini-empty-text">还没有订单，去菜谱选几道菜下单</text>
      </view>

      <view v-else class="row" @click="goOrders">
        <image class="row-img" :src="imgOf(latestOrder.items[0])" mode="aspectFill" @error="onImgErr(latestOrder.items[0])" />
        <view class="row-info">
          <text class="row-name ellipsis">{{ orderTitle(latestOrder) }}</text>
          <text class="row-meta">共 {{ latestOrder.totalServes }} 份 · {{ statusText(latestOrder.status) }}</text>
        </view>
        <text class="row-tag">{{ latestOrder.dishCount }} 道</text>
        <text class="row-arrow">›</text>
      </view>
    </view>

    <!-- 我的收藏：只预览一行 -->
    <view class="card">
      <view class="card-head">
        <text class="card-title">我的收藏</text>
        <text class="card-more" @click="goFavorites">全部 ›</text>
      </view>

      <view v-if="!latestFav" class="mini-empty">
        <text class="mini-empty-text">还没有收藏，在菜谱列表点 ♡ 就能收藏</text>
      </view>

      <view v-else class="row" @click="goDetail(latestFav)">
        <image class="row-img" :src="imgOf(latestFav)" mode="aspectFill" @error="onImgErr(latestFav)" />
        <view class="row-info">
          <text class="row-name ellipsis">{{ latestFav.name }}</text>
          <text class="row-meta">{{ latestFav.time }} 分钟 · {{ latestFav.kcal }} kcal · {{ stars(latestFav.difficulty) }}</text>
        </view>
        <text class="row-arrow">›</text>
      </view>
    </view>

    <!-- 我学会的菜：只预览一行 -->
    <view class="card">
      <view class="card-head">
        <text class="card-title">我学会的菜</text>
        <text class="card-more" @click="goLearned">全部 ›</text>
      </view>

      <view v-if="!latestLearned" class="mini-empty">
        <text class="mini-empty-text">在菜谱详情页点「我学会做这道菜了」，就会记在这里</text>
      </view>

      <view v-else class="row" @click="goDetail(latestLearned)">
        <image class="row-img" :src="imgOf(latestLearned)" mode="aspectFill" @error="onImgErr(latestLearned)" />
        <view class="row-info">
          <text class="row-name ellipsis">{{ latestLearned.name }}</text>
          <text class="row-meta">学会于 {{ fmtDate(latestLearned.learnedAt) }} · {{ latestLearned.time }} 分钟</text>
        </view>
        <text class="row-arrow">›</text>
      </view>
    </view>

    <!-- 功能 -->
    <view class="card list-card">
      <view class="feature" @click="goList">
        <text class="feature-icon">🧺</text>
        <text class="feature-name">买菜清单</text>
        <text class="feature-extra">{{ listCount }} 种</text>
        <text class="arrow">›</text>
      </view>
      <view class="feature" @click="roll">
        <text class="feature-icon">🎲</text>
        <text class="feature-name">摇一道菜</text>
        <text class="arrow">›</text>
      </view>
      <view class="feature" @click="onAbout">
        <text class="feature-icon">ℹ️</text>
        <text class="feature-name">关于</text>
        <text class="arrow">›</text>
      </view>
    </view>

    <view class="danger" @click="onClearData">
      <text class="danger-text">清空我的数据</text>
    </view>

    <view class="version">今天吃什么 v1.0.0 · 菜谱形态参考 HowToCook（Unlicense）</view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { stars, randomRecipe } from '@/common/data.js'
import {
  store,
  favoriteList,
  learnedList,
  learnedCount as getLearnedCount,
  setNickname,
  clearAllData,
  ORDER_STATUS
} from '@/common/store.js'
import { cloudEnabled } from '@/common/cloud.js'
import { statusBarH, fmtDate, toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const statusBarHeight = ref(statusBarH())

/** 用户名：没设置时显示占位 */
const displayName = computed(() => store.nickname || '未命名')

/**
 * 名字相关的轻提示：直接显示在昵称下方，3 秒自动消失。
 * 用页面内提示而不是弹窗，是因为改名的失败原因很轻（重名/为空），
 * 弹窗要额外点一次「知道了」，打断感太强。
 */
const nameTip = ref('')
const nameTipType = ref('warn')   // warn | ok
let nameTipTimer = null

function showNameTip(msg, type = 'warn') {
  nameTip.value = msg
  nameTipType.value = type
  if (nameTipTimer) clearTimeout(nameTipTimer)
  nameTipTimer = setTimeout(() => {
    nameTip.value = ''
  }, 3000)
}
/** 副标题随云同步状态变化 */
const syncHint = computed(() => {
  if (!cloudEnabled()) return '本地模式，收藏和清单只存在这台手机上'
  return store.nickname ? '点击昵称可修改 · 数据已同步到云端' : '点击设置用户名，换手机也不丢'
})

/**
 * 编辑用户名。
 * 头像固定不开放上传，所以这里只改昵称 —— 也正因为不采集头像，
 * 无需配置「用户隐私保护指引」即可上架。
 */
/**
 * 清空数据。二次确认里把「会清什么、不会清什么」写清楚，
 * 避免用户以为头像或昵称也被清掉。
 */
function onClearData() {
  uni.showModal({
    title: '清空我的数据？',
    content: '订单、收藏、我学会的菜、已选、买菜清单都会被清空，云端一起清。昵称和头像保留。此操作不可撤销。',
    confirmText: '清空',
    confirmColor: '#E2603A',
    success: (res) => {
      if (!res.confirm) return
      clearAllData()
      toast('已清空')
    }
  })
}

function editName() {
  uni.showModal({
    title: '给自己起个名字',
    editable: true,
    placeholderText: '最多 12 个字，不能重名',
    content: store.nickname || '',
    confirmText: '保存',
    confirmColor: '#E2603A',
    success: async (res) => {
      if (!res.confirm) return
      const input = (res.content || '').trim()
      if (!input) {
        showNameTip('名字不能为空')
        return
      }
      uni.showLoading({ title: '检查中', mask: true })
      const r = await setNickname(input)
      uni.hideLoading()

      if (r.ok) {
        showNameTip('已保存', 'ok')
        return
      }
      if (r.reason === 'taken') {
        showNameTip('「' + r.name + '」已经被别人用了，换一个吧')
        // 轻震一下，重名时手感更明确（部分设备不支持，忽略失败）
        try { uni.vibrateShort({ type: 'light' }) } catch (e) {}
        return
      }
      showNameTip('名字不能为空')
    }
  })
}

const favCount = computed(() => store.favorites.length)
const orderCount = computed(() => store.orders.length)
const listCount = computed(() => store.shopping.length)
const learnedCount = computed(() => getLearnedCount())

const latestOrder = computed(() => store.orders[0] || null)
const latestFav = computed(() => favoriteList()[0] || null)
const latestLearned = computed(() => learnedList()[0] || null)

function statusText(st) {
  return (ORDER_STATUS[st] || ORDER_STATUS.todo).text
}

function orderTitle(o) {
  if (o.dishCount === 1) return o.items[0].name
  return o.items[0].name + ' 等'
}

function goOrders() {
  uni.switchTab({ url: '/pages/order/list' })
}

function goFavorites() {
  uni.navigateTo({ url: '/pages/mine/favorites' })
}

function goLearned() {
  uni.navigateTo({ url: '/pages/mine/learned' })
}

function goList() {
  uni.navigateTo({ url: '/pages/list/list' })
}

function goDetail(r) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
}

function roll() {
  const r = randomRecipe()
  toast('今天就做：' + r.name)
  setTimeout(() => {
    uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
  }, 600)
}

function onAbout() {
  uni.showModal({
    title: '关于「今天吃什么」',
    content:
      '一个生活实用小 Demo：菜谱全部量化到克/毫升/分钟，支持按份数换算、食材反查、自动合并的买菜清单。\n\n内容形态参考开源项目 HowToCook《程序员做饭指南》（Unlicense 公共领域）。数据保存在你的微信账号下：换台手机重新打开，收藏和订单都在。',
    showCancel: false,
    confirmColor: '#E2603A'
  })
}
</script>

<style lang="scss" scoped>
@import './mine.scss';
</style>

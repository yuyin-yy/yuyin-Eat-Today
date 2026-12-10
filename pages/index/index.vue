<template>
  <view class="page">
    <!-- 顶部 -->
    <view class="header">
      <view :style="{ height: statusBarHeight + 'px' }"></view>
      <view class="nav">
        <text class="nav-title">今天吃什么</text>
        <text class="nav-sub">{{ total }} 道量化菜谱</text>
      </view>
      <view class="search" @click="goSearch">
        <text class="search-icon">🔍</text>
        <text class="search-ph">搜菜名，或搜「鸡蛋」看我冰箱里有啥能做</text>
      </view>
      <view class="header-deco"></view>
    </view>

    <!-- 金刚区 -->
    <view class="quick">
      <view v-for="q in quicks" :key="q.id" class="quick-item" @click="onQuick(q)">
        <view class="quick-icon" :style="{ background: q.color }">{{ q.icon }}</view>
        <text class="quick-name">{{ q.name }}</text>
      </view>
    </view>

    <!-- 摇一道大卡 -->
    <view class="roll" @click="rollOne">
      <view class="roll-left">
        <text class="roll-title">不知道吃什么？</text>
        <text class="roll-sub">摇一道，30 秒后就开始做饭</text>
      </view>
      <view class="roll-btn">
        <text class="roll-dice">🎲</text>
        <text class="roll-btn-text">摇一道</text>
      </view>
    </view>

    <!-- 轮播 -->
    <swiper
      class="banner"
      :indicator-dots="true"
      indicator-color="rgba(255,255,255,0.45)"
      indicator-active-color="#ffffff"
      autoplay
      circular
      :interval="4200"
    >
      <swiper-item v-for="b in banners" :key="b.id">
        <view class="banner-item" @click="onBanner(b)">
          <image class="banner-img" :src="b.img" mode="aspectFill" />
          <view class="banner-text">
            <text class="banner-title">{{ b.title }}</text>
            <text class="banner-sub">{{ b.sub }}</text>
          </view>
        </view>
      </swiper-item>
    </swiper>

    <!-- 新手友好 -->
    <view class="sec-head">
      <view class="sec-title-wrap">
        <text class="sec-title">新手第一道</text>
        <text class="sec-sub">一次就能成</text>
      </view>
      <text class="sec-more" @click="goRecipe">全部 ›</text>
    </view>

    <scroll-view scroll-x class="hots" :show-scrollbar="false">
      <view class="hots-inner">
        <view v-for="r in easyList" :key="r.id" class="hot-card" @click="goDetail(r)">
          <image class="hot-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
          <text class="hot-name ellipsis">{{ r.name }}</text>
          <view class="hot-meta">
            <text class="meta-item">{{ r.time }} 分钟</text>
            <text class="meta-dot">·</text>
            <text class="meta-item">{{ r.kcal }} kcal</text>
          </view>
        </view>
      </view>
    </scroll-view>

    <!-- 快手菜 -->
    <view class="sec-head">
      <view class="sec-title-wrap">
        <text class="sec-title">15 分钟能上桌</text>
      </view>
    </view>

    <view class="grid">
      <view v-for="r in fastList" :key="r.id" class="gcard" @click="goDetail(r)">
        <image class="gcard-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
        <view class="gcard-body">
          <text class="gcard-name ellipsis">{{ r.name }}</text>
          <text class="gcard-desc ellipsis">{{ r.desc }}</text>
          <view class="gcard-meta">
            <text class="stars">{{ stars(r.difficulty) }}</text>
            <text class="meta-item">{{ r.time }}分钟</text>
          </view>
        </view>
      </view>
    </view>

    <view class="footer-tip">菜谱内容形态参考开源项目 HowToCook（Unlicense）</view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { RECIPES, BANNERS, randomRecipe, stars } from '@/common/data.js'
import { store } from '@/common/store.js'
import { statusBarH, toast, vibrate } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const statusBarHeight = ref(statusBarH())
const total = RECIPES.length
const banners = BANNERS

const quicks = [
  { id: 'q1', icon: '🎲', name: '摇一道', color: '#E8F5F2', action: 'random' },
  { id: 'q2', icon: '🥚', name: '食材反查', color: '#FFF3E6', action: 'search' },
  { id: 'q3', icon: '🧺', name: '买菜清单', color: '#EAF1FF', action: 'list' },
  { id: 'q4', icon: '⚡', name: '快手菜', color: '#F3EEFF', action: 'fast' }
]

const easyList = RECIPES.filter((r) => r.difficulty === 1).slice(0, 6)
const fastList = RECIPES.filter((r) => r.time <= 15).slice(0, 6)

onShow(() => {
  // 首次进入给个轻提示，说明数据存本机
  if (!store.inited) return
})

function onQuick(q) {
  if (q.action === 'random') {
    rollOne()
    return
  }
  if (q.action === 'search') {
    uni.setStorageSync('EAT_FOCUS_SEARCH', 1)
    uni.switchTab({ url: '/pages/recipe/recipe' })
    return
  }
  if (q.action === 'list') {
    uni.navigateTo({ url: '/pages/list/list' })
    return
  }
  uni.setStorageSync('EAT_FILTER_FAST', 1)
  uni.switchTab({ url: '/pages/recipe/recipe' })
}

function rollOne() {
  const r = randomRecipe()
  vibrate()
  toast('今天就做：' + r.name)
  setTimeout(() => {
    uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
  }, 600)
}

function onBanner(b) {
  if (b.link === 'random') {
    rollOne()
  } else {
    uni.setStorageSync('EAT_FOCUS_SEARCH', 1)
    uni.switchTab({ url: '/pages/recipe/recipe' })
  }
}

function goSearch() {
  uni.setStorageSync('EAT_FOCUS_SEARCH', 1)
  uni.switchTab({ url: '/pages/recipe/recipe' })
}

function goRecipe() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}

function goDetail(r) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
}
</script>

<style lang="scss" scoped>
@import './index.scss';
</style>

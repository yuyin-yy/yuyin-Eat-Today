<template>
  <view class="page" v-if="order">
    <!-- 状态头 -->
    <view class="hero">
      <view class="hero-top">
        <view class="hero-left">
          <text class="status-text">{{ statusOf.text }}</text>
          <text class="status-sub">{{ fmtTime(order.createdAt) }} 下单</text>
        </view>
        <view class="hero-right">
          <text class="hero-num">{{ order.dishCount }}</text>
          <text class="hero-unit">道菜</text>
          <text class="hero-dot">·</text>
          <text class="hero-num">{{ order.totalServes }}</text>
          <text class="hero-unit">份</text>
        </view>
      </view>
    </view>

    <!-- 按菜分组：每道菜 → 它的食材 -->
    <view v-for="(it, idx) in order.items" :key="it.recipeId" class="dish-card">
      <view class="dish-head">
        <image class="dish-img" :src="imgOf(it)" mode="aspectFill" @error="onImgErr(it)" />
        <view class="dish-info">
          <view class="dish-title-row">
            <text class="dish-index">{{ idx + 1 }}</text>
            <text class="dish-name">{{ it.name }}</text>
            <text class="dish-serves">×{{ it.serves }} 份</text>
          </view>
          <text class="dish-meta">{{ it.time }} 分钟 · {{ difficultyText(it.difficulty) }}</text>
        </view>
        <text class="dish-link" @click="goRecipe(it)">看做法 ›</text>
      </view>

      <view class="ing-list">
        <view v-for="(ing, i) in ingredientsOf(it)" :key="i" class="ing-row" :class="{ main: ing.main }">
          <view class="ing-dot"></view>
          <text class="ing-name">{{ ing.n }}</text>
          <text class="ing-amount">{{ fmtAmount(ing.a * it.serves) }}{{ ing.u }}</text>
        </view>
      </view>

      <view class="dish-foot">
        <text class="dish-foot-text">{{ ingredientsOf(it).length }} 种食材，按 {{ it.serves }} 份计算</text>
        <text class="dish-add" @click="addOneDish(it)">加入买菜清单</text>
      </view>
    </view>

    <view class="page-pad"></view>

    <!-- 底部操作 -->
    <view class="bottom-bar">
      <view class="btn-ghost" @click="onDelete">删除订单</view>
      <view v-if="order.status === 'todo'" class="btn-primary main" @click="toReady">食材已备齐</view>
      <view v-else-if="order.status === 'ready'" class="btn-primary main" @click="toDone">做完了</view>
      <view v-else class="btn-primary main" @click="onReorder">再来一次</view>
    </view>
  </view>

  <view v-else class="empty">
    <view class="empty-icon">🧾</view>
    <text class="empty-text">订单不存在或已删除</text>
    <view class="empty-btn" @click="goOrders">回订单列表</view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { findRecipe, difficultyText } from '@/common/data.js'
import {
  findOrder,
  ORDER_STATUS,
  setOrderStatus,
  removeOrder,
  reorder,
  addRecipeToList
} from '@/common/store.js'
import { fmtTime, fmtAmount, toast, vibrate } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const order = ref(null)

const statusOf = computed(() => {
  if (!order.value) return ORDER_STATUS.todo
  return ORDER_STATUS[order.value.status] || ORDER_STATUS.todo
})

onLoad((options) => {
  order.value = findOrder(options && options.id)
})

/** 取这道菜的原始食材（按份数换算在模板里做） */
function ingredientsOf(it) {
  const r = findRecipe(it.recipeId)
  return r ? r.ingredients : []
}

function goRecipe(it) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + it.recipeId })
}

function addOneDish(it) {
  const r = findRecipe(it.recipeId)
  if (!r) return
  addRecipeToList(r, it.serves)
  toast(it.name + ' 的食材已加入清单')
}

function toReady() {
  setOrderStatus(order.value.id, 'ready')
  order.value = findOrder(order.value.id)
  vibrate()
  toast('已标记食材备齐')
}

function toDone() {
  setOrderStatus(order.value.id, 'done')
  order.value = findOrder(order.value.id)
  vibrate()
  toast('已完成，已记入「做过」并回收清单')
}

function onReorder() {
  const n = reorder(order.value)
  toast('已加入 ' + n + ' 道菜')
  setTimeout(() => {
    uni.navigateTo({ url: '/pages/cart/cart' })
  }, 500)
}

function onDelete() {
  uni.showModal({
    title: '删除订单',
    content: '删除这单（含 ' + order.value.dishCount + ' 道菜）？已加入买菜清单的食材不受影响。',
    confirmColor: '#C9502A',
    success: (res) => {
      if (res.confirm) {
        removeOrder(order.value.id)
        toast('已删除')
        setTimeout(() => uni.navigateBack(), 500)
      }
    }
  })
}

function goOrders() {
  uni.switchTab({ url: '/pages/order/list' })
}
</script>

<style lang="scss" scoped>
@import './detail.scss';
</style>

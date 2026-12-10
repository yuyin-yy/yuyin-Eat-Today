<template>
  <view class="page">
    <!-- 空态 -->
    <view v-if="!items.length" class="empty">
      <view class="empty-icon">🧺</view>
      <text class="empty-text">还没有选菜</text>
      <text class="empty-tip">在菜谱列表点 ＋ 选份数加入，可以一次选好几道菜</text>
      <view class="empty-btn" @click="goRecipe">去选菜</view>
    </view>

    <template v-else>
      <!-- 概览 -->
      <view class="summary">
        <view class="sum-left">
          <text class="sum-title">已选 {{ dishCount }} 道菜</text>
          <text class="sum-sub">共 {{ serveCount }} 份 · 预计 {{ maxTime }} 分钟</text>
        </view>
        <text class="sum-clear" @click="onClear">清空</text>
      </view>

      <!-- 菜品 -->
      <view class="card">
        <view v-for="it in items" :key="it.recipeId" class="row">
          <image class="row-img" :src="imgOf(it)" mode="aspectFill" @error="onImgErr(it)" @click="goDetail(it.recipeId)" />
          <view class="row-info">
            <text class="row-name ellipsis" @click="goDetail(it.recipeId)">{{ it.name }}</text>
            <text class="row-meta">{{ it.time }} 分钟 · {{ difficultyText(it.difficulty) }}</text>
            <view class="row-bottom">
              <view class="stepper">
                <view class="step" @click="changeCartServes(it.recipeId, -1)">−</view>
                <text class="qty">{{ it.serves }}</text>
                <view class="step on" @click="changeCartServes(it.recipeId, 1)">+</view>
              </view>
              <text class="row-del" @click="onRemove(it.recipeId)">删除</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 提示 -->
      <view class="notice">
        <text class="notice-title">下单后会怎样</text>
        <text class="notice-line">· 生成 1 个订单，包含上面这 {{ dishCount }} 道菜</text>
        <text class="notice-line">· 每道菜的食材按各自份数，自动并入买菜清单</text>
        <text class="notice-line">· 重复食材会合并（两道菜都用葱只买一次）</text>
      </view>

      <view class="page-pad"></view>

      <!-- 底部提交 -->
      <view class="bottom-bar">
        <view class="sum">
          <text class="sum-label">共 {{ dishCount }} 道 · {{ serveCount }} 份</text>
        </view>
        <view class="btn-primary submit" @click="onSubmit">提交订单</view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import {
  store,
  changeCartServes,
  removeFromCart,
  clearCart,
  cartDishCount,
  cartServeCount,
  cartMaxTime,
  createOrder
} from '@/common/store.js'
import { difficultyText } from '@/common/data.js'
import { toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const items = computed(() => store.cart)
const dishCount = computed(() => cartDishCount())
const serveCount = computed(() => cartServeCount())
const maxTime = computed(() => cartMaxTime())

function onRemove(recipeId) {
  removeFromCart(recipeId)
}

function onClear() {
  uni.showModal({
    title: '清空已选',
    content: '确定把已选的 ' + dishCount.value + ' 道菜全部移除？',
    confirmColor: '#E2603A',
    success: (res) => {
      if (res.confirm) {
        clearCart()
        toast('已清空')
      }
    }
  })
}

function onSubmit() {
  if (!items.value.length) return
  const order = createOrder()
  if (!order) {
    toast('提交失败，请重试')
    return
  }
  uni.setStorageSync('EAT_ORDER_STATUS', 'todo')
  toast('已下单 ' + order.dishCount + ' 道菜')
  setTimeout(() => {
    uni.switchTab({ url: '/pages/order/list' })
  }, 600)
}

function goRecipe() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}

function goDetail(recipeId) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + recipeId })
}
</script>

<style lang="scss" scoped>
@import './cart.scss';
</style>

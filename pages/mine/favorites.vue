<template>
  <view class="page">
    <view class="head">
      <text class="head-title">我的收藏</text>
      <text class="head-sub">共 {{ list.length }} 道</text>
    </view>

    <view v-if="!list.length" class="empty">
      <view class="empty-icon">♡</view>
      <text class="empty-text">还没有收藏</text>
      <text class="empty-tip">在菜谱列表点每行右上角的 ♡ 就能收藏</text>
      <view class="empty-btn" @click="goRecipe">去逛菜谱</view>
    </view>

    <view v-else class="card">
      <view v-for="r in list" :key="r.id" class="row" @click="goDetail(r)">
        <image class="row-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
        <view class="row-info">
          <text class="row-name ellipsis">{{ r.name }}</text>
          <text class="row-meta">{{ r.time }} 分钟 · {{ r.kcal }} kcal · {{ stars(r.difficulty) }}</text>
        </view>
        <text class="row-remove" @click.stop="onRemove(r.id)">取消</text>
      </view>
    </view>

    <view class="tip">取消收藏不会影响你的订单和学会记录</view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { stars } from '@/common/data.js'
import { favoriteList, toggleFavorite } from '@/common/store.js'
import { toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const list = computed(() => favoriteList())

function goDetail(r) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
}

function onRemove(id) {
  toggleFavorite(id)
  toast('已取消收藏')
}

function goRecipe() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}
</script>

<style lang="scss" scoped>
@import './favorites.scss';
</style>

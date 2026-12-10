<template>
  <view class="page">
    <view class="head">
      <text class="head-title">我学会的菜</text>
      <text class="head-sub">已学会 {{ list.length }} 道</text>
    </view>

    <view v-if="!list.length" class="empty">
      <view class="empty-icon">👩‍🍳</view>
      <text class="empty-text">还没有标记学会的菜</text>
      <text class="empty-tip">做成功一道菜后，在菜谱详情页点「我学会做这道菜了」</text>
      <view class="empty-btn" @click="goRecipe">去逛菜谱</view>
    </view>

    <view v-else class="card">
      <view v-for="r in list" :key="r.id" class="row" @click="goDetail(r)">
        <image class="row-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
        <view class="row-info">
          <text class="row-name ellipsis">{{ r.name }}</text>
          <text class="row-meta">学会于 {{ fmtDate(r.learnedAt) }} · {{ r.time }} 分钟 · {{ stars(r.difficulty) }}</text>
        </view>
        <text class="row-remove" @click.stop="onRemove(r)">取消</text>
      </view>
    </view>

    <view class="tip">「学会」是你自己标记的能力，跟订单记录分开：订单记的是买过什么，这里记的是你真的会做了。</view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { stars } from '@/common/data.js'
import { learnedList, unmarkLearned } from '@/common/store.js'
import { fmtDate, toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const list = computed(() => learnedList())

function goDetail(r) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
}

function onRemove(r) {
  uni.showModal({
    title: '取消学会',
    content: '把「' + r.name + '」从学会清单里移除？',
    confirmColor: '#E2603A',
    success: (res) => {
      if (res.confirm) {
        unmarkLearned(r.id)
        toast('已移除')
      }
    }
  })
}

function goRecipe() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}
</script>

<style lang="scss" scoped>
@import './learned.scss';
</style>

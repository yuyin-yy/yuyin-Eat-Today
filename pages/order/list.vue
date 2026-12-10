<template>
  <view class="page">
    <!-- 筛选 -->
    <view class="tabs">
      <view
        v-for="t in tabs"
        :key="t.id"
        class="tab"
        :class="{ on: active === t.id }"
        @click="active = t.id"
      >
        <text class="tab-text">{{ t.name }}</text>
        <text v-if="countOf(t.id)" class="tab-count">{{ countOf(t.id) }}</text>
        <view v-if="active === t.id" class="tab-line"></view>
      </view>
    </view>

    <!-- 订单列表：一个订单 = 一次提交，可含多道菜 -->
    <view v-if="list.length" class="list">
      <view v-for="o in list" :key="o.id" class="order" @click="goDetail(o)">
        <view class="head">
          <text class="time">{{ fmtTime(o.createdAt) }}</text>
          <text class="status" :style="{ color: statusOf(o).color }">{{ statusOf(o).text }}</text>
        </view>

        <!-- 概要：图 + 共几道菜 -->
        <view class="thumb-row">
          <view class="thumbs">
            <image
              v-for="(it, i) in o.items.slice(0, 3)"
              :key="i"
              class="thumb"
              :src="imgOf(it)"
              mode="aspectFill"
              @error="onImgErr(it)"
            />
            <text v-if="o.items.length > 3" class="more">+{{ o.items.length - 3 }}</text>
          </view>
          <view class="brief">
            <text class="brief-main">共 {{ o.dishCount }} 道菜</text>
            <text class="brief-sub">{{ o.totalServes }} 份 · {{ maxTime(o) }} 分钟</text>
          </view>
        </view>

        <!-- 菜名清单 -->
        <view class="dishes">
          <view
            v-for="(it, i) in shownItems(o)"
            :key="i"
            class="dish"
          >
            <text class="dish-name ellipsis">{{ it.name }}</text>
            <text class="dish-serves">×{{ it.serves }} 份</text>
          </view>
          <text v-if="o.items.length > 3" class="toggle" @click.stop="toggle(o.id)">
            {{ expanded[o.id] ? '收起 ▴' : '还有 ' + (o.items.length - 3) + ' 道菜，展开 ▾' }}
          </text>
        </view>

        <view class="foot">
          <text class="act danger" @click.stop="onDelete(o)">删除</text>
          <view class="acts">
            <text v-if="o.status === 'todo'" class="act primary" @click.stop="toReady(o)">食材已备齐</text>
            <text v-else-if="o.status === 'ready'" class="act primary" @click.stop="toDone(o)">做完了</text>
            <text class="act" @click.stop="reorderOrder(o)">再来一次</text>
          </view>
        </view>
      </view>
    </view>

    <!-- 空态 -->
    <view v-else class="empty">
      <view class="empty-icon">🍳</view>
      <text class="empty-text">还没有{{ activeName }}订单</text>
      <text class="empty-tip">在菜谱列表点 ＋ 选份数加入，可以一次选好几道菜一起下单</text>
      <view class="empty-btn" @click="goRecipeList">去选菜</view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, reactive } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import {
  store,
  ORDER_STATUS,
  setOrderStatus,
  removeOrder,
  reorder
} from '@/common/store.js'
import { fmtTime, toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const tabs = [
  { id: 'all', name: '全部' },
  { id: 'todo', name: '待买菜' },
  { id: 'ready', name: '已备齐' },
  { id: 'done', name: '已完成' }
]

const active = ref('all')
const expanded = reactive({})

const list = computed(() => {
  const all = store.orders || []
  if (active.value === 'all') return all
  return all.filter((o) => o.status === active.value)
})

const activeName = computed(() => {
  const t = tabs.find((x) => x.id === active.value)
  return t && t.id !== 'all' ? t.name : ''
})

onLoad((options) => {
  if (options && options.status && tabs.some((t) => t.id === options.status)) {
    active.value = options.status
  }
})

onShow(() => {
  const want = uni.getStorageSync('EAT_ORDER_STATUS')
  if (want) {
    uni.removeStorageSync('EAT_ORDER_STATUS')
    if (tabs.some((t) => t.id === want)) active.value = want
  }
})

function countOf(id) {
  if (id === 'all') return store.orders.length
  return store.orders.filter((o) => o.status === id).length
}

function statusOf(o) {
  return ORDER_STATUS[o.status] || ORDER_STATUS.todo
}

function maxTime(o) {
  return o.items.reduce((m, i) => Math.max(m, i.time || 0), 0)
}

function shownItems(o) {
  return expanded[o.id] ? o.items : o.items.slice(0, 3)
}

function toggle(id) {
  expanded[id] = !expanded[id]
}

function toReady(o) {
  setOrderStatus(o.id, 'ready')
  toast('已标记食材备齐')
}

function toDone(o) {
  setOrderStatus(o.id, 'done')
  toast('已完成，已记入「做过」并回收清单')
}

function reorderOrder(o) {
  const n = reorder(o)
  toast('已加入 ' + n + ' 道菜')
  setTimeout(() => {
    uni.navigateTo({ url: '/pages/cart/cart' })
  }, 500)
}

function onDelete(o) {
  uni.showModal({
    title: '删除订单',
    content: '删除这单（含 ' + o.dishCount + ' 道菜）？买菜清单不受影响。',
    confirmColor: '#C9502A',
    success: (res) => {
      if (res.confirm) {
        removeOrder(o.id)
        toast('已删除')
      }
    }
  })
}

function goDetail(o) {
  uni.navigateTo({ url: '/pages/order/detail?id=' + o.id })
}

function goRecipeList() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}
</script>

<style lang="scss" scoped>
@import './list.scss';
</style>

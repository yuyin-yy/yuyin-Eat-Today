<template>
  <view class="page">
    <!-- 顶部：搜索 -->
    <view class="header">
      <view :style="{ height: statusBarHeight + 'px' }"></view>
      <view class="nav">
        <view class="search">
          <text class="search-icon">🔍</text>
          <input
            v-model="keyword"
            class="search-input"
            :focus="focusSearch"
            placeholder="搜菜名或食材，如「鸡蛋」「土豆」"
            placeholder-class="ph"
            confirm-type="search"
            @input="onInput"
          />
          <text v-if="keyword" class="search-clear" @click="clearKeyword">✕</text>
        </view>
      </view>

      <!-- 筛选 -->
      <view class="filters">
        <view
          v-for="f in filters"
          :key="f.id"
          class="filter"
          :class="{ on: filterId === f.id }"
          @click="pickFilter(f.id)"
        >
          {{ f.name }}
        </view>
      </view>
    </view>

    <!-- 搜索态 -->
    <view v-if="keyword" class="wrap">
      <view class="result-head">
        <text class="result-title">搜到 {{ results.length }} 道</text>
        <text class="result-tip">按食材反查：冰箱里有啥就搜啥</text>
      </view>
      <scroll-view scroll-y class="list full">
        <view v-for="r in results" :key="r.id" class="row" @click="goDetail(r)">
          <image class="row-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
          <view class="row-info">
            <text class="row-name ellipsis">{{ r.name }}</text>
            <text class="row-desc ellipsis">{{ r.desc }}</text>
            <view class="row-tags">
              <text class="tag-time">{{ r.time }} 分钟</text>
              <text class="tag-kcal">{{ r.kcal }} kcal</text>
              <text class="stars">{{ stars(r.difficulty) }}</text>
            </view>
          </view>
          <view class="fav" @click.stop="onFav(r.id)">
            <text :class="['fav-icon', { on: isFavorite(r.id) }]">{{ isFavorite(r.id) ? '♥' : '♡' }}</text>
          </view>
          <view class="add-btn" @click.stop="openServe(r)">＋</view>
        </view>
        <view v-if="!results.length" class="empty">
          <view class="empty-icon">🥚</view>
          <text class="empty-text">没找到含「{{ keyword }}」的菜</text>
          <view class="empty-btn" @click="clearKeyword">清空搜索</view>
        </view>
        <view class="list-pad"></view>
      </scroll-view>
    </view>

    <!-- 分类态 -->
    <view v-else class="body">
      <scroll-view scroll-y class="rail" :scroll-into-view="railInto" :scroll-with-animation="true">
        <view
          v-for="c in categories"
          :key="c.id"
          :id="'rail-' + c.id"
          class="rail-item"
          :class="{ active: activeCat === c.id }"
          @click="pickCat(c.id)"
        >
          <text class="rail-text">{{ c.name }}</text>
        </view>
        <view class="rail-pad"></view>
      </scroll-view>

      <scroll-view
        scroll-y
        class="list"
        :scroll-into-view="listInto"
        :scroll-with-animation="true"
        @scroll="onListScroll"
      >
        <view v-for="c in categories" :key="c.id" :id="'sec-' + c.id" class="sec">
          <view class="sec-title">
            <text class="sec-name">{{ c.name }}</text>
            <text class="sec-count">{{ listOf(c.id).length }} 道</text>
          </view>

          <view v-for="r in listOf(c.id)" :key="r.id" class="row" @click="goDetail(r)">
            <image class="row-img" :src="imgOf(r)" mode="aspectFill" @error="onImgErr(r)" />
            <view class="row-info">
              <text class="row-name ellipsis">{{ r.name }}</text>
              <text class="row-desc ellipsis">{{ r.desc }}</text>
              <view class="row-tags">
                <text class="tag-time">{{ r.time }} 分钟</text>
                <text class="tag-kcal">{{ r.kcal }} kcal</text>
                <text class="stars">{{ stars(r.difficulty) }}</text>
              </view>
            </view>
            <view class="fav" @click.stop="onFav(r.id)">
              <text :class="['fav-icon', { on: isFavorite(r.id) }]">{{ isFavorite(r.id) ? '♥' : '♡' }}</text>
            </view>
            <view class="add-btn" @click.stop="openServe(r)">＋</view>
          </view>

          <view v-if="!listOf(c.id).length" class="sec-empty">该分类下没有符合筛选的菜</view>
        </view>
        <view class="list-pad"></view>
      </scroll-view>
    </view>

    <!-- 已选结算条 -->
    <view v-if="cartDishes" class="cart-bar" @click="goCart">
      <view class="cart-left">
        <view class="cart-icon">
          <text class="cart-emoji">🧺</text>
          <text class="cart-badge">{{ cartServes }}</text>
        </view>
        <view class="cart-info">
          <text class="cart-title">已选 {{ cartDishes }} 道菜</text>
          <text class="cart-sub">共 {{ cartServes }} 份</text>
        </view>
      </view>
      <view class="cart-btn">去下单</view>
    </view>

    <serve-popup v-model:visible="serveVisible" :recipe="serveRecipe" @confirm="onServeConfirm" />
  </view>
</template>

<script setup>
import { ref, computed, nextTick, getCurrentInstance } from 'vue'
import { onReady, onShow } from '@dcloudio/uni-app'
import {
  CATEGORIES,
  RECIPES,
  searchRecipes,
  stars
} from '@/common/data.js'
import ServePopup from '@/components/serve-popup.vue'
import {
  isFavorite,
  toggleFavorite,
  addToCart,
  cartDishCount,
  cartServeCount
} from '@/common/store.js'
import { statusBarH, toast } from '@/common/util.js'

const instance = getCurrentInstance()
const statusBarHeight = ref(statusBarH())
const categories = CATEGORIES

const keyword = ref('')
const focusSearch = ref(false)
const filterId = ref('all')
const activeCat = ref(CATEGORIES[0].id)
const railInto = ref('')
const listInto = ref('')

const serveVisible = ref(false)
const serveRecipe = ref(null)

/**
 * 图片兜底：远程图（云存储/CDN）加载失败时，退回本地文件，避免裂图。
 * 没配远程图时 img === imgFallback，此逻辑不会生效，零副作用。
 */
const failedImgs = ref({})
function imgOf(r) {
  return failedImgs.value[r.id] ? r.imgFallback : r.img
}
function onImgErr(r) {
  if (r.img === r.imgFallback) return
  failedImgs.value = Object.assign({}, failedImgs.value, { [r.id]: true })
}

const cartDishes = computed(() => cartDishCount())
const cartServes = computed(() => cartServeCount())

const filters = [
  { id: 'all', name: '全部' },
  { id: 'easy', name: '新手友好' },
  { id: 'fast', name: '15 分钟内' },
  { id: 'low', name: '低卡' }
]

// 各分区偏移，用于滚动联动
let secTops = []
let lock = false

function applyFilter(list) {
  if (filterId.value === 'easy') return list.filter((r) => r.difficulty === 1)
  if (filterId.value === 'fast') return list.filter((r) => r.time <= 15)
  if (filterId.value === 'low') return list.filter((r) => r.kcal <= 200)
  return list
}

const baseList = computed(() => applyFilter(RECIPES))
const results = computed(() => applyFilter(searchRecipes(keyword.value)))

function listOf(cid) {
  return baseList.value.filter((r) => r.cid === cid)
}

function measure() {
  const q = uni.createSelectorQuery().in(instance.proxy)
  q.select('.list').boundingClientRect()
  q.selectAll('.sec').boundingClientRect()
  q.exec((res) => {
    const listRect = res && res[0]
    const secs = (res && res[1]) || []
    if (!listRect || !secs.length) return
    secTops = secs
      .filter((r) => r && r.id)
      .map((r) => ({ id: r.id, top: r.top - listRect.top }))
  })
}

onReady(() => {
  nextTick(() => {
    setTimeout(measure, 150)
  })
})

onShow(() => {
  // 首页传来的意图
  if (uni.getStorageSync('EAT_FOCUS_SEARCH')) {
    uni.removeStorageSync('EAT_FOCUS_SEARCH')
    focusSearch.value = true
    setTimeout(() => {
      focusSearch.value = false
    }, 600)
  }
  if (uni.getStorageSync('EAT_FILTER_FAST')) {
    uni.removeStorageSync('EAT_FILTER_FAST')
    filterId.value = 'fast'
    remeasure()
  }
})

function remeasure() {
  nextTick(() => {
    setTimeout(measure, 150)
  })
}

function onInput() {
  // 搜索时不需要联动测量
  if (keyword.value) secTops = []
}

function clearKeyword() {
  keyword.value = ''
  remeasure()
}

function pickFilter(id) {
  filterId.value = id
  remeasure()
}

function pickCat(id) {
  if (activeCat.value === id) {
    listInto.value = ''
    nextTick(() => {
      listInto.value = 'sec-' + id
    })
    return
  }
  activeCat.value = id
  railInto.value = 'rail-' + id
  listInto.value = ''
  lock = true
  nextTick(() => {
    listInto.value = 'sec-' + id
    setTimeout(() => {
      lock = false
    }, 420)
  })
}

function onListScroll(e) {
  const top = e.detail.scrollTop
  if (lock || !secTops.length) return
  let cur = secTops[0]
  secTops.forEach((s) => {
    if (top + 10 >= s.top) cur = s
  })
  const id = String(cur.id).replace('sec-', '')
  if (id && id !== activeCat.value) {
    activeCat.value = id
    railInto.value = 'rail-' + id
  }
}

function openServe(r) {
  serveRecipe.value = r
  serveVisible.value = true
}

function onServeConfirm(payload) {
  addToCart(payload.recipe, payload.serves)
  toast('已加入已选：' + payload.recipe.name + ' ' + payload.serves + ' 份')
}

function goCart() {
  uni.navigateTo({ url: '/pages/cart/cart' })
}

function onFav(id) {
  const added = toggleFavorite(id)
  toast(added ? '已收藏' : '已取消收藏')
}

function goDetail(r) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + r.id })
}
</script>

<style lang="scss" scoped>
@import './recipe.scss';
</style>

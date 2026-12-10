<template>
  <view class="page" v-if="recipe">
    <!-- 头图 -->
    <view class="hero">
      <image class="hero-img" :src="recipe.img" mode="aspectFill" @error="onHeroErr" />
      <view class="hero-mask"></view>
      <view class="hero-badges">
        <text class="badge">{{ recipe.time }} 分钟</text>
        <text class="badge">{{ recipe.kcal }} kcal</text>
        <text class="badge">{{ difficultyText(recipe.difficulty) }}</text>
      </view>
    </view>

    <!-- 基本信息 -->
    <view class="card info">
      <text class="name">{{ recipe.name }}</text>
      <text class="desc">{{ recipe.desc }}</text>
      <view class="meta-row">
        <text class="stars">{{ stars(recipe.difficulty) }}</text>
        <text class="meta-text">难度 {{ recipe.difficulty }}/5</text>
        <text class="meta-text">{{ recipe.ingredients.length }} 种食材</text>
        <text class="meta-text">{{ recipe.steps.length }} 个步骤</text>
      </view>
    </view>

    <!-- 份数 -->
    <view class="card serves-card">
      <view class="serves-left">
        <text class="serves-title">做几人份</text>
        <text class="serves-tip">下面的食材用量会自动换算</text>
      </view>
      <view class="stepper">
        <view class="step" :class="{ off: serves <= 1 }" @click="decServes">−</view>
        <text class="serves-num">{{ serves }}</text>
        <view class="step on" @click="incServes">+</view>
      </view>
    </view>

    <!-- 食材 -->
    <view class="card">
      <view class="card-head">
        <text class="card-title">食材清单</text>
        <view class="add-all" @click="addAll">只加清单</view>
      </view>

      <view v-for="(ing, i) in recipe.ingredients" :key="i" class="ing-row">
        <view class="ing-dot" :class="{ main: ing.main }"></view>
        <text class="ing-name">{{ ing.n }}</text>
        <text class="ing-amount">{{ amountOf(ing) }}{{ ing.u }}</text>
        <view class="ing-add" @click="addOne(ing)">＋</view>
      </view>

      <view class="ing-tip">调料类（油、盐、糖）用量少，买的时候按家里余量补就行</view>
    </view>

    <!-- 步骤 -->
    <view class="card">
      <view class="card-head">
        <text class="card-title">操作步骤</text>
        <text class="card-sub">带 ⏱ 的步骤可一键计时</text>
      </view>

      <view v-for="(s, i) in recipe.steps" :key="i" class="step-row">
        <view class="step-index">{{ i + 1 }}</view>
        <view class="step-body">
          <text class="step-text">{{ s.t }}</text>

          <view v-if="s.timer" class="step-timer">
            <view
              v-if="activeTimer.index !== i"
              class="timer-btn"
              @click="startTimer(i, s.timer)"
            >
              <text class="timer-icon">⏱</text>
              <text>计时 {{ clockText(s.timer) }}</text>
            </view>
            <view v-else class="timer-running">
              <text class="timer-count">{{ clockText(activeTimer.remain) }}</text>
              <view class="timer-stop" @click="stopTimer">停止</view>
            </view>
          </view>
        </view>
      </view>

      <view class="step-done" :class="{ on: learned }" @click="onLearn">
        <text v-if="learned">✓ 已学会这道菜 · 点击取消</text>
        <text v-else>我学会做这道菜了</text>
      </view>
    </view>

    <!-- 小贴士 -->
    <view v-if="recipe.tips && recipe.tips.length" class="card">
      <view class="card-head">
        <text class="card-title">小贴士</text>
      </view>
      <view v-for="(t, i) in recipe.tips" :key="i" class="tip-row">
        <text class="tip-dot">·</text>
        <text class="tip-text">{{ t }}</text>
      </view>
    </view>

    <view class="page-pad"></view>

    <!-- 底部 -->
    <view class="bottom-bar">
      <view class="fav-btn" @click="onFav">
        <text :class="['fav-icon', { on: faved }]">{{ faved ? '♥' : '♡' }}</text>
        <text class="fav-text">{{ faved ? '已收藏' : '收藏' }}</text>
      </view>
      <view class="btn-ghost cart-entry" @click="goCart">去下单</view>
      <view class="btn-primary main" @click="onOrder">加入已选</view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onUnmounted } from 'vue'
import { onLoad, onUnload } from '@dcloudio/uni-app'
import { findRecipe, stars, difficultyText } from '@/common/data.js'
import {
  isFavorite,
  toggleFavorite,
  isLearned,
  toggleLearned,
  addRecipeToList,
  addIngredientToList,
  addToCart,
  cartDishCount
} from '@/common/store.js'
import { toast, fmtAmount, fmtClock, vibrate } from '@/common/util.js'

const recipe = ref(null)

/** 头图兜底：远程图挂了退回本地文件 */
function onHeroErr() {
  if (!recipe.value || recipe.value.img === recipe.value.imgFallback) return
  recipe.value = Object.assign({}, recipe.value, { img: recipe.value.imgFallback })
}
const serves = ref(1)
const faved = ref(false)
const learned = ref(false)

const activeTimer = ref({ index: -1, remain: 0 })
let timerId = null

onLoad((options) => {
  const r = findRecipe(options && options.id)
  if (!r) {
    toast('菜谱不存在')
    setTimeout(() => uni.navigateBack(), 800)
    return
  }
  recipe.value = r
  faved.value = isFavorite(r.id)
  learned.value = isLearned(r.id)
  uni.setNavigationBarTitle({ title: r.name })
})

onUnload(() => {
  stopTimer()
})
onUnmounted(() => {
  stopTimer()
})

function amountOf(ing) {
  return fmtAmount(ing.a * serves.value)
}

function clockText(sec) {
  return fmtClock(sec)
}

function incServes() {
  if (serves.value < 6) serves.value++
}
function decServes() {
  if (serves.value > 1) serves.value--
}

function onFav() {
  faved.value = toggleFavorite(recipe.value.id)
  toast(faved.value ? '已收藏' : '已取消收藏')
}

function onLearn() {
  learned.value = toggleLearned(recipe.value.id)
  vib()
  toast(learned.value ? '已加入「我学会的菜」' : '已取消')
}

function vib() {
  vibrate()
}

function addAll() {
  const n = addRecipeToList(recipe.value, serves.value)
  toast('已加入 ' + n + ' 种食材到清单')
}

function onOrder() {
  addToCart(recipe.value, serves.value)
  vib()
  toast('已加入已选：' + serves.value + ' 份，共 ' + cartDishCount() + ' 道菜')
}

function goCart() {
  if (!cartDishCount()) {
    toast('还没选菜')
    return
  }
  uni.navigateTo({ url: '/pages/cart/cart' })
}

function addOne(ing) {
  addIngredientToList(ing, serves.value, recipe.value.name)
  toast(ing.n + ' 已加入清单')
}

/* ---------- 计时器 ---------- */
function startTimer(index, sec) {
  stopTimer()
  activeTimer.value = { index, remain: sec }
  timerId = setInterval(() => {
    const t = activeTimer.value
    if (t.remain <= 1) {
      t.remain = 0
      clearInterval(timerId)
      timerId = null
      activeTimer.value = { index: -1, remain: 0 }
      vib()
      uni.showModal({
        title: '计时结束',
        content: '第 ' + (index + 1) + ' 步时间到，可以下一步了',
        showCancel: false,
        confirmColor: '#E2603A'
      })
      return
    }
    t.remain -= 1
  }, 1000)
}

function stopTimer() {
  if (timerId) {
    clearInterval(timerId)
    timerId = null
  }
  activeTimer.value = { index: -1, remain: 0 }
}
</script>

<style lang="scss" scoped>
@import './detail.scss';
</style>

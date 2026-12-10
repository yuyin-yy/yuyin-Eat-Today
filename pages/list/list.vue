<template>
  <view class="page">
    <!-- 视图切换 -->
    <view class="switch">
      <view class="switch-item" :class="{ on: mode === 'dish' }" @click="mode = 'dish'">
        <text class="switch-text">按菜看</text>
        <text class="switch-sub">{{ dishCount }} 道</text>
      </view>
      <view class="switch-item" :class="{ on: mode === 'merge' }" @click="mode = 'merge'">
        <text class="switch-text">合并买</text>
        <text class="switch-sub">{{ mergeTotal }} 种</text>
      </view>
    </view>

    <!-- ========== 按菜看：每道菜一张卡 ========== -->
    <template v-if="mode === 'dish'">
      <view v-if="!groups.length" class="empty">
        <view class="empty-icon">🧺</view>
        <text class="empty-text">还没有待买的菜</text>
        <text class="empty-tip">去菜谱选几道菜下单，这里会按菜列出要买的东西</text>
        <view class="empty-btn" @click="goRecipe">去选菜</view>
      </view>

      <template v-else>
        <view class="hint">
          <text class="hint-text">按「未完成的订单」分组，每道菜列出各自要买的食材</text>
        </view>

        <view v-for="(g, gi) in groups" :key="g.recipeId" class="dish-card">
          <view class="dish-head">
            <text class="dish-index">{{ gi + 1 }}</text>
            <image class="dish-img" :src="imgOf(g)" mode="aspectFill" @error="onImgErr(g)" />
            <view class="dish-info">
              <text class="dish-name ellipsis">{{ g.name }}</text>
              <text class="dish-meta">{{ g.ingredients.length }} 种食材 · ×{{ g.serves }} 份</text>
            </view>
            <text class="dish-link" @click="goRecipeDetail(g)">看做法 ›</text>
          </view>

          <view class="ing-list">
            <view
              v-for="(ing, i) in g.ingredients"
              :key="i"
              class="ing-row"
              :class="{ main: ing.main }"
            >
              <view class="ing-dot"></view>
              <text class="ing-name">{{ ing.n }}</text>
              <text class="ing-amount">{{ fmtAmount(ing.a * g.serves) }}{{ ing.u }}</text>
            </view>
          </view>

          <view class="dish-foot">
            <text class="dish-foot-text">{{ g.fromOrders }} 个订单包含这道菜</text>
            <text class="dish-add" @click="addDish(g)">整道加入合并清单</text>
          </view>
        </view>
      </template>
    </template>

    <!-- ========== 合并买：跨菜去重总量 ========== -->
    <template v-else>
      <view class="merge-head">
        <view class="merge-left">
          <text class="merge-title">合计 {{ mergeTotal }} 种食材</text>
          <text class="merge-sub">已买 {{ checkedCount }} 种</text>
        </view>
        <view class="merge-tools">
          <text class="merge-tool" @click="onRemoveChecked">删除已买</text>
          <text class="merge-tool danger" @click="onClear">清空</text>
        </view>
      </view>

      <view class="progress">
        <view class="progress-inner" :style="{ width: percent + '%' }"></view>
      </view>

      <view v-if="!mergeTotal" class="empty">
        <view class="empty-icon">📋</view>
        <text class="empty-text">合并清单是空的</text>
        <text class="empty-tip">下单时食材会自动进来，也可以在「按菜看」里逐道加</text>
      </view>

      <view v-else class="card">
        <view
          v-for="item in shopping"
          :key="item.key"
          class="mrow"
          :class="{ done: item.checked }"
        >
          <view class="check" :class="{ on: item.checked }" @click="toggleShoppingChecked(item.key)">
            <text v-if="item.checked" class="check-icon">✓</text>
          </view>
          <view class="m-main" @click="toggleShoppingChecked(item.key)">
            <view class="m-top">
              <text class="m-name">{{ item.name }}</text>
              <text class="m-amount">{{ fmtAmount(item.amount) }}{{ item.unit }}</text>
            </view>
            <text v-if="item.from.length" class="m-from">用于：{{ item.from.join('、') }}</text>
          </view>
          <view class="m-del" @click="onRemove(item.key)">✕</view>
        </view>
      </view>

      <view class="tip">合并视图按「食材 + 单位」加总，买菜时照这张单买就行。</view>
    </template>

    <view class="page-pad"></view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { findRecipe } from '@/common/data.js'
import {
  store,
  toggleShoppingChecked,
  removeShopping,
  removeChecked,
  clearShopping,
  shoppingCount,
  shoppingCheckedCount,
  addRecipeToList
} from '@/common/store.js'
import { fmtAmount, toast } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const mode = ref('dish') // dish：按菜分级 | merge：跨菜合并

/* ---------- 按菜看 ---------- */
const groups = computed(() => {
  const map = {}
  // 只取未完成订单里的菜
  store.orders
    .filter((o) => o.status !== 'done')
    .forEach((o) => {
      o.items.forEach((it) => {
        if (map[it.recipeId]) {
          map[it.recipeId].serves += it.serves
          map[it.recipeId].fromOrders += 1
        } else {
          map[it.recipeId] = {
            recipeId: it.recipeId,
            name: it.name,
            img: it.img,
            serves: it.serves,
            fromOrders: 1
          }
        }
      })
    })
  return Object.keys(map).map((k) => {
    const g = map[k]
    const r = findRecipe(g.recipeId)
    g.ingredients = r ? r.ingredients : []
    return g
  })
})

const dishCount = computed(() => groups.value.length)

/* ---------- 合并买 ---------- */
const shopping = computed(() => store.shopping)
const mergeTotal = computed(() => shoppingCount())
const checkedCount = computed(() => shoppingCheckedCount())
const percent = computed(() => {
  if (!mergeTotal.value) return 0
  return Math.round((checkedCount.value / mergeTotal.value) * 100)
})

function addDish(g) {
  const r = findRecipe(g.recipeId)
  if (!r) return
  addRecipeToList(r, g.serves)
  toast(g.name + ' 已加入合并清单')
}

function onRemove(key) {
  removeShopping(key)
}

function onRemoveChecked() {
  if (!checkedCount.value) {
    toast('还没有勾选已买的食材')
    return
  }
  removeChecked()
  toast('已删除已买食材')
}

function onClear() {
  if (!mergeTotal.value) return
  uni.showModal({
    title: '清空清单',
    content: '确定清空全部 ' + mergeTotal.value + ' 种食材？',
    confirmColor: '#E2603A',
    success: (res) => {
      if (res.confirm) {
        clearShopping()
        toast('已清空')
      }
    }
  })
}

function goRecipe() {
  uni.switchTab({ url: '/pages/recipe/recipe' })
}

function goRecipeDetail(g) {
  uni.navigateTo({ url: '/pages/recipe/detail?id=' + g.recipeId })
}
</script>

<style lang="scss" scoped>
@import './list.scss';
</style>

<template>
  <view v-if="visible && recipe" class="mask" @click="close">
    <view class="sheet" @click.stop>
      <!-- 头部 -->
      <view class="head">
        <image class="head-img" :src="imgOf(recipe)" mode="aspectFill" @error="onImgErr(recipe)" />
        <view class="head-info">
          <text class="head-name">{{ recipe.name }}</text>
          <text class="head-desc">{{ recipe.desc }}</text>
          <view class="head-meta">
            <text class="stars">{{ stars(recipe.difficulty) }}</text>
            <text class="meta-item">{{ recipe.time }} 分钟</text>
            <text class="meta-dot">·</text>
            <text class="meta-item">{{ recipe.kcal }} kcal</text>
          </view>
        </view>
        <view class="close" @click="close">✕</view>
      </view>

      <!-- 份数 -->
      <view class="serves">
        <view class="serves-label">
          <text class="serves-title">做几人份</text>
          <text class="serves-tip">食材用量会按份数自动换算</text>
        </view>
        <view class="stepper">
          <view class="step" :class="{ off: serves <= 1 }" @click="dec">−</view>
          <text class="serves-num">{{ serves }}</text>
          <view class="step on" @click="inc">+</view>
        </view>
      </view>

      <!-- 食材预览 -->
      <view class="ing-box">
        <view class="ing-head">
          <text class="ing-title">食材（{{ recipe.ingredients.length }} 种）</text>
          <text class="ing-more">下单后自动进买菜清单</text>
        </view>
        <view class="ing-list">
          <view v-for="(ing, i) in previewIngredients" :key="i" class="ing-item">
            <view class="ing-dot" :class="{ main: ing.main }"></view>
            <text class="ing-name">{{ ing.n }}</text>
            <text class="ing-amount">{{ fmtAmount(ing.a * serves) }}{{ ing.u }}</text>
          </view>
          <text v-if="recipe.ingredients.length > 6" class="ing-more-line">
            还有 {{ recipe.ingredients.length - 6 }} 种，下单后可在清单里看全
          </text>
        </view>
      </view>

      <!-- 底部 -->
      <view class="foot">
        <view class="clear-btn" @click="onClear">清除</view>
        <view class="btn-primary confirm" @click="onConfirm">加入已选 · {{ serves }} 份</view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { stars } from '@/common/data.js'
import { fmtAmount } from '@/common/util.js'
import { imgOf, onImgErr } from '@/common/img.js'

const props = defineProps({
  visible: { type: Boolean, default: false },
  recipe: { type: Object, default: null }
})
const emit = defineEmits(['update:visible', 'confirm'])

const serves = ref(1)

watch(
  () => props.visible,
  (v) => {
    if (v) serves.value = 1
  }
)

const previewIngredients = computed(() => {
  if (!props.recipe) return []
  return props.recipe.ingredients.slice(0, 6)
})

function inc() {
  if (serves.value < 6) serves.value++
}
function dec() {
  if (serves.value > 1) serves.value--
}

function close() {
  emit('update:visible', false)
}

function onClear() {
  serves.value = 1
  emit('update:visible', false)
}

function onConfirm() {
  emit('confirm', { recipe: props.recipe, serves: serves.value })
  emit('update:visible', false)
}
</script>

<style lang="scss" scoped>
@import './serve-popup.scss';
</style>

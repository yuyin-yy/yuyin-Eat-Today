<script>
import { hydrate, syncFromCloud } from './common/store.js'
import { initCloud, cloudEnabled } from './common/cloud.js'

export default {
  onLaunch() {
    // 1. 先读本地缓存 —— 同步执行，首屏立刻有数据，不等网络
    hydrate()

    // 2. 初始化云环境。没填 cloudEnv 时自动降级为纯本地，不影响任何功能
    const ok = initCloud()

    // 3. 异步与云端对齐（不 await，不阻塞启动）
    if (ok) syncFromCloud()

    console.log('[今天吃什么] App Launch | 云同步:', ok ? '已启用' : '本地模式')
    if (!cloudEnabled()) {
      console.log('[今天吃什么] 提示：common/config.js 的 cloudEnv 为空，数据只存本机')
    }
  },
  onShow() {},
  onHide() {}
}
</script>

<style lang="scss">
@import './App.scss';
</style>

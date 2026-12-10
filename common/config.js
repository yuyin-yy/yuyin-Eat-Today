/**
 * 运行时配置
 *
 * 图片有三种玩法，改这里一行就能切，不用碰页面和数据文件：
 *
 *   A. 全用本地
 *      imageBase: ''      imageMode: 'local'
 *      → static/img/recipes/{id}.jpg，秒开、离线可用，占主包 1.0MB
 *
 *   B. 混合（★ 当前就是这档）
 *      imageBase: 云存储前缀    imageMode: 'local'
 *      → 现有 60 道继续用本地（一次网络请求都不会发）；
 *        以后新加的菜（common/image-map.js 里没登记）才走云端，主包不随菜谱增长
 *
 *   C. 全云端（上线转正 + 存储权限开好之后才用）
 *      imageBase: 同上    imageMode: 'cloud'
 *      → 全部走云存储；真机验证正常后可以删掉 static/img/recipes/，主包降到 500KB 以内
 *
 * ⚠️ 当前环境限制（2026-11-04 实测）
 *    云开发「微信体验版（免费）」的存储权限是锁死的，改不成「所有用户可读」。
 *    也就是说：你在开发者工具/自己手机能看到图，换成别人打开可能是 403。
 *    → 所以默认仍走本地，云端只作为「以后新增菜」的通道，不影响现在任何人；
 *      等上线转正式环境、存储权限改成「所有用户可读，仅创建者可写」后，
 *      再把 imageMode 改成 'cloud' 才是安全的。
 *
 * 两种地址形式的区别（别混）
 *   cloud://<环境ID>.<存储桶>/recipes/      ← 推荐。File ID 形式，不用配域名白名单
 *   https://<环境ID>.tcb.qcloud.la/recipes/  ← https 直链，必须进 downloadFile 合法域名
 */
export const CONFIG = {
  // 云开发环境 ID（已填：cloud1，AppID wx98b7871dd464a823）
  cloudEnv: 'cloud1-d1gbh28gmb6bd205b',

  // 云存储图片前缀，末尾必须带斜杠。留空 = 不启用云端图片
  // 取值来源：云开发控制台 → 存储 → 文件列表的「File ID」列，截到 recipes/ 为止
  imageBase: 'cloud://cloud1-d1gbh28gmb6bd205b.636c-cloud1-d1gbh28gmb6bd205b-1522633178/recipes/',

  // 想用 https 直链就换这条（记得先把域名加进 downloadFile 合法域名，否则真机白图）
  // imageBase: 'https://cloud1-d1gbh28gmb6bd205b.tcb.qcloud.la/recipes/',

  // 图片扩展名。用 .jpg 不用 .webp：真机上本地 WebP 加载不稳定（会全白且不报错）
  imageExt: '.jpg',

  // local = 本地优先（本地没有才走云端）；cloud = 云端优先（失败自动回退本地）
  imageMode: 'local'
}

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'

// Element Plus 全局样式（按需引入自动处理组件样式，这里只引基础重置）
import 'element-plus/theme-chalk/index.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
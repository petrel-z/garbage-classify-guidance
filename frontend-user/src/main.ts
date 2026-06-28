import { createApp } from 'vue'
import { createPinia } from 'pinia'
import vant from 'vant'
import router from './router'
import App from './App.vue'

// Vant 样式
import 'vant/lib/index.css'

// 全局主题
import './styles/theme.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(vant)
app.mount('#app')

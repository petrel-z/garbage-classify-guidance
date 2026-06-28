import { createApp } from 'vue'
import { createPinia } from 'pinia'
import vant, {
  setToastDefaultOptions,
  setDialogDefaultOptions,
  setNotifyDefaultOptions,
} from 'vant'
import router from './router'
import App from './App.vue'

// Vant 样式
import 'vant/lib/index.css'

// 全局主题
import './styles/theme.css'

// 提高 Vant 弹层 z-index，避免被其他元素遮挡
setToastDefaultOptions({ zIndex: 9999 })
setDialogDefaultOptions({ zIndex: 9999 })
setNotifyDefaultOptions({ zIndex: 9999 })

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(vant)
app.mount('#app')

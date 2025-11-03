import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { router } from './router'
import './style.css'
import 'vue3-toastify/dist/index.css'
import Vue3Toastify from 'vue3-toastify'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(Vue3Toastify, { autoClose: 2500, position: 'top-right' })
app.mount('#app')



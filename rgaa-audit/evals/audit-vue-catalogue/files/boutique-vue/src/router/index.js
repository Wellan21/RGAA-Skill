import { createRouter, createWebHistory } from 'vue-router'
import Catalogue from '../views/Catalogue.vue'
import Tarifs from '../views/Tarifs.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Catalogue, meta: { title: 'Catalogue - La Boutique' } },
    { path: '/tarifs', component: Tarifs, meta: { title: 'Tarifs de livraison - La Boutique' } },
  ],
})

router.afterEach((to) => {
  document.title = to.meta.title ?? 'La Boutique'
})

export default router

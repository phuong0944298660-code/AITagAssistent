import { createRouter, createWebHistory } from 'vue-router'
import ChatView from '@/views/ChatView.vue'
import TagSearchView from '@/views/TagSearchView.vue'
import CaseLibraryView from '@/views/CaseLibraryView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'chat',
      component: ChatView
    },
    {
      path: '/tags',
      name: 'tagSearch',
      component: TagSearchView
    },
    {
      path: '/cases',
      name: 'caseLibrary',
      component: CaseLibraryView
    }
  ]
})

export default router

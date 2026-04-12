import { reactive } from 'vue'

export const layoutState = reactive({
  sidebarCollapsed: true
})

export function toggleSidebar() {
  layoutState.sidebarCollapsed = !layoutState.sidebarCollapsed
}

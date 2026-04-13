import { createRouter, createWebHistory } from 'vue-router'
import AirspaceQuery from '../components/AirspaceQuery.vue'
import FlightPlan from '../components/FlightPlan.vue'
import AccidentWarning from '../components/AccidentWarning.vue'
import DataCenter from '../components/DataCenter.vue'
import NoFlyZoneManager from '../components/NoFlyZoneManager.vue'
import DecisionPanel from '../components/DecisionPanel.vue'

const routes = [
  {
    path: '/',
    name: 'AirspaceQuery',
    component: AirspaceQuery
  },
  {
    path: '/flight-plan',
    name: 'FlightPlan',
    component: FlightPlan
  },
  {
    path: '/accident-warning',
    name: 'AccidentWarning',
    component: AccidentWarning
  },
  {
    path: '/data-center',
    name: 'DataCenter',
    component: DataCenter
  },
  {
    path: '/no-fly-zones',
    name: 'NoFlyZoneManager',
    component: NoFlyZoneManager
  },
  {
    path: '/decision',
    name: 'DecisionPanel',
    component: DecisionPanel
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router

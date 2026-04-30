import { createRouter, createWebHistory } from 'vue-router'
import AirspaceQuery from '../components/AirspaceQuery.vue'
import FlightPlan from '../components/FlightPlan.vue'
import OperationCenter from '../components/OperationCenter.vue'
import NoFlyZoneManager from '../components/NoFlyZoneManager.vue'
import DecisionPanel from '../components/DecisionPanel.vue'
import LawDatabase from '../components/LawDatabase.vue'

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
    path: '/data-center',
    name: 'OperationCenter',
    component: OperationCenter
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
  },
  {
    path: '/law-database',
    name: 'LawDatabase',
    component: LawDatabase
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router

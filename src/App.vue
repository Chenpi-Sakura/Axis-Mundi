<template>
  <Layout>
    <router-view />
  </Layout>
</template>

<script setup>
import { onMounted, onUnmounted } from 'vue'
import Layout from './components/Layout.vue'
import { startUavPolling, stopUavPolling } from './stores/uavStore'

onMounted(() => {
  startUavPolling()
})

onUnmounted(() => {
  stopUavPolling()
})
</script>

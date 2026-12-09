<script setup>

defineProps({ genero: { type: String, required: true } })
</script>

<template>
  <span class="tag genero" :title="genero">{{ genero }}</span>
</template>

<style scoped>
.genero { display: inline-flex; align-items: center; gap: 0.3rem; }
</style>

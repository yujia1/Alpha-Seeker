<template>
  <section class="grid">
    <div class="card">
      <h2 style="margin:0">Strategy</h2>
      <div class="tabs">
        <router-link to="/strategy/long" class="tab" active-class="active">Long Strategy</router-link>
        <router-link to="/strategy/short" class="tab" active-class="active">Short Strategy</router-link>
      </div>
    </div>
    <router-view />
  </section>
</template>

<script setup lang="ts"></script>

<style scoped>
.tabs { display: flex; gap: 10px; margin-top: 8px; }
.tab { padding: 6px 10px; border: 1px solid var(--color-border, #1f2a3a); border-radius: 8px; text-decoration: none; color: var(--color-text, #e8eef6); background: var(--color-background-soft, #0e141c); }
.tab.active { background: var(--brand, #5aa2ff); color: #06121e; border-color: #3b7bd9; }
</style>



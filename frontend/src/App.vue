<template>
  <div>
    <header class="topbar">
      <a class="brand" href="/">AlphaSeeker</a>
      <nav class="nav">
        <router-link to="/">Dashboard</router-link>
        <router-link to="/options">Options</router-link>
        <router-link to="/strategy">Strategy</router-link>
      </nav>
    </header>
    <main class="container">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts"></script>

<style scoped></style>



<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref(route.query.authError ? 'Unable to verify your session. Please try again.' : '')
const submitting = ref(false)

async function login() {
  error.value = ''
  submitting.value = true
  try {
    const response = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: username.value, password: password.value }),
    })
    if (response.status === 401) {
      error.value = 'Invalid username or password.'
      return
    }
    if (!response.ok) throw new Error(`Login failed (${response.status})`)
    password.value = ''
    await router.push('/admin/')
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'Unable to reach the server.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main>
    <h1>Log in</h1>
    <form @submit.prevent="login">
      <p><label>Username <input v-model="username" autocomplete="username" required /></label></p>
      <p><label>Password <input v-model="password" type="password" autocomplete="current-password" required /></label></p>
      <p v-if="error" role="alert">{{ error }}</p>
      <button type="submit" :disabled="submitting">Log in</button>
    </form>
    <p><RouterLink to="/">Home</RouterLink></p>
  </main>
</template>
<template>
  <span class="nova-word" dir="ltr">
    <svg viewBox="0 0 48 48" width="39" height="39" aria-hidden="true" fill="currentColor">
      <path
        v-for="i in 12"
        :key="i"
        :transform="'rotate(' + i * 30 + ' 24 24)'"
        d="M23 19Q12 10 21 1Q28 3 25 19Z"
      />
    </svg>
    <span>nova<span>home</span></span></span
  >
</template>

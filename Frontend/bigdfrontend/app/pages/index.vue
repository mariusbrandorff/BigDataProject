<script setup lang="ts">
</script>

<template>
  <UDashboardPanel id="home">
    <template #header>
      <UDashboardNavbar title="Overview">
        <template #leading>
          <UDashboardSidebarCollapse />
        </template>

        <template #right>
          <AssetsAddModal />
        </template>
      </UDashboardNavbar>
    </template>

    <template #body>
      <HomeStats />
      <HomeChart />
    </template>
  </UDashboardPanel>
</template>
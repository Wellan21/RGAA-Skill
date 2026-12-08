<template>
  <div class="layout">
    <div class="header">
      <router-link to="/" class="logo"><img src="/logo.svg" alt="La Boutique - accueil" /></router-link>
      <div class="menu">
        <router-link to="/">Catalogue</router-link>
        <router-link to="/tarifs">Tarifs</router-link>
      </div>
    </div>
    <div class="content">
      <router-view />
    </div>
    <div class="footer">Contact : contact@laboutique.fr</div>
  </div>
</template>

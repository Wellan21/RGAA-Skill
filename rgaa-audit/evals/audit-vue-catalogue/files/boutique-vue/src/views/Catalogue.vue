<template>
  <h1>Notre catalogue</h1>

  <video src="/promo.mp4" autoplay loop></video>

  <label for="tri">Trier par</label>
  <select id="tri" @change="router.push({ query: { tri: $event.target.value } })">
    <option value="prix">Prix</option>
    <option value="nouveaute">Nouveauté</option>
  </select>

  <h3>Nouveautés</h3>
  <div class="grid">
    <div class="card" v-for="p in produits" :key="p.id">
      <img :src="p.image" alt="image" />
      <span class="name">{{ p.nom }}</span>
      <span class="price" :class="{ promo: p.promo }">{{ p.prix }} €</span>
      <a :href="`/produit/${p.id}`">En savoir plus</a>
      <button id="ajout-panier" @click="ajouter(p)">
        <svg viewBox="0 0 24 24"><path d="M7 18c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z" /></svg>
      </button>
    </div>
  </div>
  <p class="panier-info" v-if="ajoute">Produit ajouté au panier</p>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
const router = useRouter()
const ajoute = ref(false)
const produits = ref([])
function ajouter(p) {
  ajoute.value = true
}
</script>

<style scoped>
.promo { color: #e30613; }
.grid { display: grid; width: 1280px; grid-template-columns: repeat(4, 1fr); }
</style>

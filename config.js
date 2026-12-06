'use strict'

// Éditeur du catalogue de la borne SAV (custom_ui info-beamer).
// Logique de codes / préfixes / filtrage : catalog-model.js (fonctions globales).

const OFFERS_PER_PAGE = 50
const DAYS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
const DEFAULT_ASSET = 'fallback.jpg'

function new_uuid() {
  let uuid = "", i, random
  for (i = 0; i < 32; i++) {
    random = Math.random() * 16 | 0
    if (i == 8 || i == 12 || i == 16 || i == 20) uuid += "-"
    uuid += (i == 12 ? 4 : (i == 16 ? (random & 3 | 8) : random)).toString(16)
  }
  return uuid
}

function default_hours() {
  let hours = []
  for (let day = 0; day < 7; day++) {
    hours.push({closed: day == 6, open: '08:30', close: '19:30'})
  }
  return hours
}

// Complète une configuration reçue d'info-beamer (copie, jamais modifiée sur place).
function normalize_config(config) {
  let c = JSON.parse(JSON.stringify(config || {}))
  if (!Array.isArray(c.categories)) c.categories = []
  if (!Array.isArray(c.offers)) c.offers = []
  if (!c.code_counters || typeof c.code_counters != 'object' || Array.isArray(c.code_counters))
    c.code_counters = {}
  if (!Array.isArray(c.banner_messages)) c.banner_messages = []
  if (!Array.isArray(c.opening_hours) || c.opening_hours.length != 7) c.opening_hours = default_hours()
  return c
}

function find_index(list, id) {
  for (let i = 0; i < list.length; i++) {
    if (list[i].id == id) return i
  }
  return -1
}

const store = new Vuex.Store({
  strict: true,
  state: {
    assets: {},
    node_assets: {},
    config: normalize_config({}),
  },
  getters: {
    all_assets(state) {
      let assets = {}
      for (let asset_id in state.assets) {
        assets[asset_id] = state.assets[asset_id]
      }
      for (let asset_id in state.node_assets) {
        assets[asset_id] = state.node_assets[asset_id]
      }
      return assets
    },
    category_by_id(state) {
      let by_id = {}
      for (const category of state.config.categories) {
        by_id[category.id] = category
      }
      return by_id
    },
  },
  mutations: {
    init(state, {assets, node_assets, config}) {
      state.assets = assets || {}
      state.node_assets = node_assets || {}
      state.config = config
    },
    set_config(state, {key, val}) {
      Vue.set(state.config, key, val)
    },

    // Offres
    add_offer(state, {id, category_id, asset_id, added}) {
      const category = state.config.categories[find_index(state.config.categories, category_id)]
      let code = ''
      if (category.kind != 'info') {
        const r = allocateCode(state.config.code_counters, category.prefix)
        code = r.code
        state.config.code_counters = r.counters
      }
      state.config.offers.push({
        id: id, category: category_id, code: code,
        asset: asset_id, added: added, ends: '',
      })
    },
    update_offer(state, {id, key, val}) {
      const idx = find_index(state.config.offers, id)
      if (idx != -1) Vue.set(state.config.offers[idx], key, val)
    },
    delete_offer(state, id) {
      const idx = find_index(state.config.offers, id)
      if (idx != -1) state.config.offers.splice(idx, 1)
    },

    // Catégories
    add_category(state, {id}) {
      state.config.categories.push({
        id: id, name: 'Nouvelle catégorie', kind: 'offers', prefix: '',
        tile: DEFAULT_ASSET, on_summary: true, in_idle: true,
        show_name: true, show_count: true,
      })
    },
    update_category(state, {id, key, val}) {
      const idx = find_index(state.config.categories, id)
      if (idx != -1) Vue.set(state.config.categories[idx], key, val)
    },
    move_category(state, {id, delta}) {
      const list = state.config.categories
      const idx = find_index(list, id)
      const target = idx + delta
      if (idx == -1 || target < 0 || target >= list.length) return
      const moved = list.splice(idx, 1)[0]
      list.splice(target, 0, moved)
    },
    delete_category(state, id) {
      const idx = find_index(state.config.categories, id)
      if (idx != -1) state.config.categories.splice(idx, 1)
    },

    // Bandeau
    add_message(state) {
      state.config.banner_messages.push({text: ''})
    },
    update_message(state, {index, text}) {
      Vue.set(state.config.banner_messages, index, {text: text})
    },
    delete_message(state, index) {
      state.config.banner_messages.splice(index, 1)
    },

    // Horaires
    update_hours(state, {day, key, val}) {
      Vue.set(state.config.opening_hours[day], key, val)
    },
  },
  actions: {
    init({commit}, {assets, node_assets, config}) {
      commit('init', {assets, node_assets, config: normalize_config(config)})
    },
  },
})

// Bouton d'ouverture du sélecteur d'assets info-beamer, avec aperçu.
Vue.component('asset-select', {
  template: `
    <div class='nowrap'>
      <asset-thumb :spec='value' css='thumb-small'/>
      <button class='btn btn-default btn-sm' @click='choose'>{{title}}</button>
    </div>
  `,
  props: ['value', 'title'],
  methods: {
    async choose() {
      const selected = await ib.assetChooser({
        selected_asset_spec: this.value,
        filter: ['image'],
      })
      if (selected) {
        this.$emit('input', selected.id)
      }
    },
  },
})

Vue.component('asset-thumb', {
  template: `
    <img v-if='asset' :class='css' :src='asset.thumb + "?size=100&crop=none"' :title='asset.filename'>
    <span v-else class='missing'>Image introuvable</span>
  `,
  props: ['spec', 'css'],
  computed: {
    asset() {
      return this.$store.getters.all_assets[this.spec]
    },
  },
})

// Onglet 1 : offres
Vue.component('offers-tab', {
  template: `
    <div>
      <h3>Ajouter une offre</h3>
      <div class='form-inline'>
        <select class='form-control' v-model='add_category'>
          <option :value='null' disabled>Choisir une catégorie…</option>
          <option v-for='c in categories' :value='c.id'>
            {{c.name}}{{c.kind == "info" ? " (informations)" : " (" + c.prefix + ")"}}
          </option>
        </select>
        <button class='btn btn-primary' @click='add_offer' :disabled='!add_category'>
          Ajouter une offre
        </button>
      </div>
      <div class='error' v-if='add_error'>{{add_error}}</div>
      <div class='text-success' v-if='add_message'>{{add_message}}</div>

      <h3>Offres ({{filtered.length}})</h3>
      <div class='form-inline'>
        <select class='form-control' v-model='filter_category'>
          <option :value='null'>Toutes les catégories</option>
          <option v-for='c in categories' :value='c.id'>{{c.name}}</option>
        </select>
        <input class='form-control' v-model='query' placeholder='Rechercher un code (ex. TV001)'>
      </div>

      <div class='pager' v-if='page_count > 1'>
        <button class='btn btn-default btn-sm' :disabled='current_page == 0' @click='page = current_page - 1'>
          ← Précédentes
        </button>
        Page {{current_page + 1}} / {{page_count}}
        <button class='btn btn-default btn-sm' :disabled='current_page >= page_count - 1' @click='page = current_page + 1'>
          Suivantes →
        </button>
      </div>

      <table class='table table-condensed'>
        <thead>
          <tr>
            <th>Aperçu</th>
            <th>Code</th>
            <th>Catégorie</th>
            <th>Ajoutée le</th>
            <th>Retirer automatiquement le</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for='offer in visible' :key='offer.id'>
            <td><asset-thumb :spec='offer.asset' css='thumb'/></td>
            <td><b>{{offer.code || "—"}}</b></td>
            <td>{{category_name(offer.category)}}</td>
            <td class='nowrap'>{{format_date(offer.added)}}</td>
            <td>
              <input type='date' class='form-control input-sm' :value='offer.ends'
                @change='set_ends(offer, $event.target.value)'>
            </td>
            <td class='text-right'>
              <button class='btn btn-danger btn-sm' @click='delete_offer(offer)'>Supprimer</button>
            </td>
          </tr>
        </tbody>
      </table>
      <div class='alert alert-info' v-if='filtered.length == 0'>Aucune offre.</div>
    </div>
  `,
  data: () => ({
    add_category: null,
    add_error: null,
    add_message: null,
    filter_category: null,
    query: '',
    page: 0,
  }),
  computed: {
    categories() {
      return this.$store.state.config.categories
    },
    filtered() {
      return filterOffers(this.$store.state.config.offers, {
        category: this.filter_category,
        query: this.query.trim(),
      })
    },
    page_count() {
      return Math.max(1, Math.ceil(this.filtered.length / OFFERS_PER_PAGE))
    },
    current_page() {
      return Math.min(this.page, this.page_count - 1)
    },
    visible() {
      const start = this.current_page * OFFERS_PER_PAGE
      return this.filtered.slice(start, start + OFFERS_PER_PAGE)
    },
  },
  watch: {
    filter_category() { this.page = 0 },
    query() { this.page = 0 },
  },
  methods: {
    category_name(id) {
      const category = this.$store.getters.category_by_id[id]
      return category ? category.name : '(catégorie supprimée)'
    },
    format_date(iso) {
      const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '')
      return m ? m[3] + '/' + m[2] + '/' + m[1] : ''
    },
    async add_offer() {
      this.add_error = null
      this.add_message = null
      const category = this.$store.getters.category_by_id[this.add_category]
      if (!category) {
        this.add_error = 'Choisissez une catégorie.'
        return
      }
      if (category.kind != 'info') {
        const config = this.$store.state.config
        const error = validatePrefix(category.prefix, config.categories, config.code_counters, category.id)
        if (error) {
          this.add_error = 'Préfixe de la catégorie « ' + category.name + ' » invalide : ' + error
          return
        }
      }
      const selected = await ib.assetChooser({filter: ['image']})
      if (!selected) return
      const id = new_uuid()
      this.$store.commit('add_offer', {
        id: id,
        category_id: category.id,
        asset_id: selected.id,
        added: todayISO(),
      })
      const offers = this.$store.state.config.offers
      const offer = offers[find_index(offers, id)]
      this.add_message = offer.code
        ? 'Offre ' + offer.code + ' ajoutée.'
        : 'Page d\'informations ajoutée.'
    },
    set_ends(offer, value) {
      this.$store.commit('update_offer', {id: offer.id, key: 'ends', val: value || ''})
    },
    delete_offer(offer) {
      const label = offer.code ? 'l\'offre ' + offer.code : 'cette page d\'informations'
      if (confirm('Supprimer ' + label + ' ?')) {
        this.$store.commit('delete_offer', offer.id)
      }
    },
  },
})

// Onglet 2 : catégories
Vue.component('categories-tab', {
  template: `
    <div>
      <div class='category' v-for='(c, index) in categories' :key='c.id'>
        <div class='row'>
          <div class='col-xs-4'>
            <label>Nom</label>
            <input class='form-control' :value='c.name' @input='update(c, "name", $event.target.value)'>
          </div>
          <div class='col-xs-3'>
            <label>Type</label>
            <select class='form-control' :value='c.kind' :disabled='has_offers(c)'
              :title='has_offers(c) ? "Type verrouillé : la catégorie contient des offres ou des pages" : ""'
              @change='update(c, "kind", $event.target.value)'>
              <option value='offers'>Offres</option>
              <option value='info'>Informations</option>
            </select>
          </div>
          <div class='col-xs-2'>
            <label>Préfixe</label>
            <input class='form-control' maxlength='4' :value='c.prefix'
              :disabled='c.kind == "info"'
              :title='c.kind == "info" ? "Pas de code pour les pages d’informations" : "Les offres existantes gardent leur code ; les nouvelles prennent ce préfixe"'
              @input='update(c, "prefix", $event.target.value.toUpperCase())'>
          </div>
          <div class='col-xs-3 text-right'>
            <label>&nbsp;</label><br>
            <button class='btn btn-default btn-sm' :disabled='index == 0' @click='move(c, -1)' title='Monter'>↑</button>
            <button class='btn btn-default btn-sm' :disabled='index == categories.length - 1' @click='move(c, 1)' title='Descendre'>↓</button>
            <button class='btn btn-danger btn-sm' @click='remove(c)'>Supprimer</button>
          </div>
        </div>
        <div class='error' v-if='prefix_error(c)'>{{prefix_error(c)}}</div>
        <div class='row' style='margin-top: 8px'>
          <div class='col-xs-5'>
            <label>Image de tuile <small class='text-muted'>(520×394)</small></label>
            <asset-select :value='c.tile' title='Choisir…' @input='update(c, "tile", $event)'/>
          </div>
          <div class='col-xs-7'>
            <div class='checkbox'>
              <label>
                <input type='checkbox' :checked='c.on_summary'
                  @change='update(c, "on_summary", $event.target.checked)'>
                Visible au sommaire
                <span class='text-muted' v-if='c.kind == "info"'>(les pages s'ouvrent une à une, en grand)</span>
              </label>
            </div>
            <div class='checkbox'>
              <label>
                <input type='checkbox' :checked='c.in_idle'
                  @change='update(c, "in_idle", $event.target.checked)'>
                Dans le défilement au repos
              </label>
            </div>
            <div class='checkbox'>
              <label>
                <input type='checkbox' :checked='c.show_name !== false'
                  @change='update(c, "show_name", $event.target.checked)'>
                Nom affiché sous la tuile
              </label>
            </div>
            <div class='checkbox'>
              <label>
                <input type='checkbox' :checked='c.show_count !== false'
                  @change='update(c, "show_count", $event.target.checked)'>
                Quantité (X) affichée sous la tuile
              </label>
            </div>
          </div>
        </div>
        <div class='alert alert-warning' style='margin: 8px 0 0' v-if='delete_errors[c.id]'>
          {{delete_errors[c.id]}}
        </div>
      </div>
      <button class='btn btn-primary' @click='add'>Ajouter une catégorie</button>
    </div>
  `,
  data: () => ({
    delete_errors: {},
  }),
  computed: {
    categories() {
      return this.$store.state.config.categories
    },
  },
  methods: {
    update(c, key, val) {
      this.$store.commit('update_category', {id: c.id, key: key, val: val})
    },
    has_offers(c) {
      return canDeleteCategory(c, this.$store.state.config.offers) != null
    },
    prefix_error(c) {
      if (c.kind == 'info') return null
      const config = this.$store.state.config
      return validatePrefix(c.prefix, config.categories, config.code_counters, c.id)
    },
    move(c, delta) {
      this.$store.commit('move_category', {id: c.id, delta: delta})
    },
    add() {
      this.$store.commit('add_category', {id: new_uuid()})
    },
    remove(c) {
      const error = canDeleteCategory(c, this.$store.state.config.offers)
      this.delete_errors = Object.assign({}, this.delete_errors, {[c.id]: error})
      if (error) return
      if (confirm('Supprimer la catégorie « ' + c.name + ' » ?')) {
        this.$store.commit('delete_category', c.id)
      }
    },
  },
})

// Onglet 3 : bandeau
Vue.component('banner-tab', {
  template: `
    <div>
      <div class='form-group'>
        <label>Texte de la barre du haut</label>
        <input type='text' class='form-control' maxlength='40' placeholder="Nos offres d'occasion"
          :value='config.header_title'
          @change='set("header_title", $event.target.value.trim())'>
        <p class='help-block'>Titre affiché en haut du sommaire et sur l'écran d'accueil du repos (dans une catégorie, c'est son nom qui s'affiche). Vide : « Nos offres d'occasion ».</p>
      </div>
      <div class='form-group'>
        <label>Mode du bandeau</label>
        <select class='form-control' :value='config.banner_mode' @change='set("banner_mode", $event.target.value)'>
          <option value='parts'>Éléments (logo, nom, messages, heure)</option>
          <option value='image'>Image unique 1920×100</option>
        </select>
      </div>
      <div class='form-group'>
        <label>Fond du bandeau</label>
        <select class='form-control' :value='config.banner_background || "transparent"'
          @change='set("banner_background", $event.target.value)'>
          <option value='transparent'>Transparent : l'image PNG garde sa transparence, sur fond blanc, texte sombre</option>
          <option value='dark'>Sombre : bande foncée, texte blanc</option>
        </select>
      </div>
      <template v-if='config.banner_mode == "image"'>
        <div class='form-group'>
          <label>Image du bandeau (1920×100)</label>
          <asset-select :value='config.banner_image' title='Choisir…' @input='set("banner_image", $event)'/>
        </div>
      </template>
      <template v-else>
        <div class='form-group'>
          <label>Logo</label>
          <asset-select :value='config.banner_logo' title='Choisir…' @input='set("banner_logo", $event)'/>
        </div>
        <div class='form-group'>
          <label>Nom</label>
          <input class='form-control' :value='config.banner_name' @input='set("banner_name", $event.target.value)'>
        </div>
        <label>Messages</label>
        <div class='input-group' style='margin-bottom: 5px' v-for='(m, index) in config.banner_messages'>
          <input class='form-control' :value='m.text' placeholder='Message court'
            @input='update_message(index, $event.target.value)'>
          <span class='input-group-btn'>
            <button class='btn btn-danger' @click='delete_message(index)'>Supprimer</button>
          </span>
        </div>
        <button class='btn btn-default' @click='add_message'>Ajouter un message</button>
      </template>
    </div>
  `,
  computed: {
    config() {
      return this.$store.state.config
    },
  },
  methods: {
    set(key, val) {
      this.$store.commit('set_config', {key: key, val: val})
    },
    add_message() {
      this.$store.commit('add_message')
    },
    update_message(index, text) {
      this.$store.commit('update_message', {index: index, text: text})
    },
    delete_message(index) {
      this.$store.commit('delete_message', index)
    },
  },
})

// Onglet 4 : réglages
Vue.component('settings-tab', {
  template: `
    <div>
      <div class='row'>
        <div class='col-xs-4 form-group' v-for='f in fields'>
          <label>{{f.title}}</label>
          <input type='number' class='form-control' :min='f.min' :value='config[f.key]'
            @change='set_int(f, $event.target)'>
        </div>
      </div>
      <h3>Nouveautés</h3>
      <p class='help-block'>
        Les offres ajoutées depuis moins de {{config.new_days}} jour(s) portent le badge
        « {{config.new_badge_text || 'Nouveau'}} » et apparaissent aussi dans une catégorie automatique.
        Elles en sortent seules une fois ce délai passé (0 = désactivé).
      </p>
      <div class='row'>
        <div class='col-xs-4 form-group'>
          <label class='checkbox-inline'>
            <input type='checkbox' :checked='config.new_category !== false'
              @change='set_value("new_category", $event.target.checked)'>
            Afficher la catégorie automatique
          </label>
        </div>
        <div class='col-xs-4 form-group'>
          <label>Nom de la catégorie</label>
          <input type='text' class='form-control' maxlength='30' placeholder='NOUVEAUTÉS'
            :value='config.new_category_name' :disabled='config.new_category === false'
            @change='set_value("new_category_name", $event.target.value.trim() || "NOUVEAUTÉS")'>
        </div>
        <div class='col-xs-4 form-group'>
          <label>Texte du badge</label>
          <input type='text' class='form-control' maxlength='20' placeholder='Nouveau'
            :value='config.new_badge_text'
            @change='set_value("new_badge_text", $event.target.value.trim() || "Nouveau")'>
        </div>
      </div>
      <div class='checkbox-inline' style='padding-left: 0'>
        <label class='checkbox-inline'>
          <input type='checkbox' :checked='config.new_category_show_name !== false'
            :disabled='config.new_category === false'
            @change='set_value("new_category_show_name", $event.target.checked)'>
          Nom affiché sous la tuile
        </label>
        <label class='checkbox-inline'>
          <input type='checkbox' :checked='config.new_category_show_count !== false'
            :disabled='config.new_category === false'
            @change='set_value("new_category_show_count", $event.target.checked)'>
          Quantité (X) affichée sous la tuile
        </label>
      </div>
      <h3>Sommaire</h3>
      <div class='checkbox'>
        <label>
          <input type='checkbox' :checked='config.summary_specials_bottom !== false'
            @change='set_value("summary_specials_bottom", $event.target.checked)'>
          Placer la catégorie des nouveautés et les pages d'informations en bas au centre (4e rangée)
        </label>
      </div>

      <h3>Horaires d'ouverture</h3>
      <p class='help-block'>En dehors de ces horaires, la borne passe en mode nuit (écran noir).</p>
      <table class='table table-condensed'>
        <tbody>
          <tr v-for='(h, day) in config.opening_hours'>
            <td><b>{{days[day]}}</b></td>
            <td>
              <label class='checkbox-inline'>
                <input type='checkbox' :checked='h.closed' @change='set_hours(day, "closed", $event.target.checked)'>
                Fermé
              </label>
            </td>
            <td class='form-inline'>
              de
              <input type='time' class='form-control input-sm' :value='h.open' :disabled='h.closed'
                @change='set_hours(day, "open", $event.target.value, $event.target)'>
              à
              <input type='time' class='form-control input-sm' :value='h.close' :disabled='h.closed'
                @change='set_hours(day, "close", $event.target.value, $event.target)'>
              <div class='error' v-if='hours_errors[day]'>{{hours_errors[day]}}</div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  `,
  data: () => ({
    days: DAYS,
    hours_errors: {},
    fields: [
      {key: 'grid_cols', title: "Colonnes de la grille d'offres", min: 1},
      {key: 'grid_rows', title: "Lignes de la grille d'offres", min: 1},
      {key: 'idle_timeout', title: 'Inactivité avant le repos (s)', min: 1},
      {key: 'idle_duration', title: 'Durée par offre au repos (s)', min: 1},
      {key: 'info_every', title: 'Une page d\'infos toutes les N offres', min: 1},
      {key: 'new_days', title: 'Nouveautés : durée (jours)', min: 0},
      {key: 'selection_max', title: 'Sélection maximale', min: 1},
    ],
  }),
  computed: {
    config() {
      return this.$store.state.config
    },
  },
  methods: {
    set_int(f, input) {
      const val = parseInt(input.value, 10)
      if (isNaN(val) || val < f.min) {
        input.value = this.config[f.key]
        return
      }
      this.$store.commit('set_config', {key: f.key, val: val})
    },
    set_value(key, val) {
      this.$store.commit('set_config', {key: key, val: val})
    },
    set_hours(day, key, val, input) {
      const h = this.config.opening_hours[day]
      if (key != 'closed') {
        const error = val ? validateHours(key == 'open' ? val : h.open, key == 'close' ? val : h.close) : null
        this.hours_errors = Object.assign({}, this.hours_errors, {[day]: error})
        if (!val || error) {
          if (input) input.value = h[key]  // valeur refusée : on réaffiche l'ancienne
          return
        }
      }
      this.$store.commit('update_hours', {day: day, key: key, val: val})
    },
  },
})

const Editor = {
  template: `
    <div>
      <ul class='nav nav-tabs tabs'>
        <li v-for='t in tabs' :class='{active: tab == t.id}'>
          <a href='#' @click.prevent='tab = t.id'>{{t.title}}</a>
        </li>
      </ul>
      <offers-tab v-if='tab == "offers"'/>
      <categories-tab v-if='tab == "categories"'/>
      <banner-tab v-if='tab == "banner"'/>
      <settings-tab v-if='tab == "settings"'/>
    </div>
  `,
  data: () => ({
    tab: 'offers',
    tabs: [
      {id: 'offers', title: 'Offres'},
      {id: 'categories', title: 'Catégories'},
      {id: 'banner', title: 'Bandeau'},
      {id: 'settings', title: 'Réglages'},
    ],
  }),
}

ib.setDefaultStyle()

ib.ready.then(() => {
  store.dispatch('init', {
    assets: ib.assets,
    node_assets: ib.node_assets,
    config: ib.config,
  })
  store.subscribe((mutation, state) => {
    ib.setConfig(state.config)
  })

  new Vue({
    el: "#app",
    store,
    render: h => h(Editor),
  })
})

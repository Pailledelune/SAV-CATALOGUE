// Données fictives pour tester l'éditeur hors d'info-beamer (voir dev/serve.py).
// Les images pointent vers des fichiers du paquet pour que les aperçus s'affichent localement.
(function () {
  var assets = {}
  for (var i = 1; i <= 20; i++) {
    assets[i] = {
      id: i,
      thumb: i % 2 ? 'fallback.jpg' : 'package.png',
      filetype: 'image',
      filename: 'produit-' + i + (i % 2 ? '.jpg' : '.png'),
      uploaded: 1764900000 + i,
    }
  }
  assets[21] = {
    id: 21, thumb: 'package-header.jpg', filetype: 'image',
    filename: 'nouvelle-photo.jpg', uploaded: 1764990000,
  }
  window.MOCK_ASSETS = assets

  window.MOCK_NODE_ASSETS = {
    'fallback.jpg': {
      id: 'fallback.jpg', thumb: 'fallback.jpg', filetype: 'image',
      filename: 'fallback.jpg', uploaded: 1764900000,
    },
    'package.png': {
      id: 'package.png', thumb: 'package.png', filetype: 'image',
      filename: 'package.png', uploaded: 1764900000,
    },
  }

  window.MOCK_DEVICES = []

  window.MOCK_ASSET_CHOOSER_RESPONSE = assets[21]

  var categories = [
    {id: 'cat-tv', name: 'TV', kind: 'offers', prefix: 'TV', tile: 1, on_summary: true, in_idle: true},
    {id: 'cat-gem', name: 'Gros électroménager', kind: 'offers', prefix: 'GEM', tile: 'fallback.jpg', on_summary: true, in_idle: true},
    {id: 'cat-infos-sav', name: 'Infos SAV', kind: 'info', prefix: '', tile: 'fallback.jpg', on_summary: false, in_idle: true},
  ]

  var offers = []
  var counters = {TV: 0, GEM: 0}
  for (var n = 1; n <= 20; n++) {
    var cat = n <= 10 ? categories[0] : (n <= 17 ? categories[1] : categories[2])
    var code = ''
    if (cat.kind !== 'info') {
      counters[cat.prefix] += 1
      code = cat.prefix + ('00' + counters[cat.prefix]).slice(-3)
    }
    offers.push({
      id: 'offer-' + n,
      category: cat.id,
      code: code,
      asset: n,
      added: '2026-11-' + ('0' + n).slice(-2),
      ends: n === 3 ? '2026-12-31' : '',
    })
  }

  var hours = []
  for (var d = 0; d < 7; d++) {
    hours.push({closed: d === 6, open: '08:30', close: '19:30'})
  }

  window.MOCK_CONFIG = {
    categories: categories,
    offers: offers,
    code_counters: counters,
    grid_cols: 3,
    grid_rows: 2,
    idle_timeout: 90,
    idle_duration: 8,
    info_every: 5,
    new_days: 7,
    selection_max: 12,
    banner_mode: 'parts',
    banner_logo: 'package.png',
    banner_name: 'E.Leclerc Sarrebourg — SAV',
    banner_messages: [{text: 'Garantie 6 mois sur tous les produits reconditionnés'}],
    banner_image: 'fallback.jpg',
    opening_hours: hours,
    calibration: '1:1',
    local_only: true,
  }
})()

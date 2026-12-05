// Logique pure de l'éditeur (codes, préfixes, filtrage des offres).
// Fonctions globales, sans module ni dépendance (ES2017).

function allocateCode(counters, prefix) {
    var next = ((counters && counters[prefix]) || 0) + 1;
    var copy = {};
    Object.keys(counters || {}).forEach(function (k) { copy[k] = counters[k]; });
    copy[prefix] = next;
    var num = String(next);
    while (num.length < 3) num = "0" + num;
    return { code: prefix + num, counters: copy };
}

function validatePrefix(prefix, categories, counters, categoryId) {
    if (typeof prefix !== "string" || !/^[A-Z]{2,4}$/.test(prefix)) {
        return "Le préfixe doit comporter 2 à 4 lettres majuscules (A-Z).";
    }
    var list = categories || [];
    for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c.kind === "info") continue;
        if (c.id === categoryId) continue;
        if (c.prefix === prefix) {
            return "Le préfixe « " + prefix + " » est déjà utilisé par une autre catégorie.";
        }
    }
    return null;
}

function isPrefixLocked(prefix, counters) {
    return !!(counters && counters[prefix] > 0);
}

function canDeleteCategory(category, offers) {
    var n = (offers || []).filter(function (o) { return o.category === category.id; }).length;
    if (n > 0) {
        return "Cette catégorie contient " + n + " offre" + (n > 1 ? "s" : "") +
            " : supprimez-les d'abord.";
    }
    return null;
}

// Heures "HH:MM" : la fermeture doit suivre l'ouverture.
function validateHours(open, close) {
    if (String(close) <= String(open)) {
        return "L'heure de fermeture doit être après l'heure d'ouverture.";
    }
    return null;
}

function codeNumber(code) {
    var m = /(\d+)$/.exec(code || "");
    return m ? parseInt(m[1], 10) : -1;
}

function filterOffers(offers, opts) {
    var category = opts && opts.category;
    var query = opts && opts.query ? String(opts.query).toLowerCase() : "";
    return (offers || [])
        .map(function (o, i) { return { o: o, i: i, n: codeNumber(o.code) }; })
        .filter(function (e) {
            if (category && e.o.category !== category) return false;
            if (query && String(e.o.code || "").toLowerCase().indexOf(query) === -1) return false;
            return true;
        })
        .sort(function (a, b) { return (b.n - a.n) || (a.i - b.i); })
        .map(function (e) { return e.o; });
}

function todayISO(date) {
    var d = date || new Date();
    var pad = function (n) { return (n < 10 ? "0" : "") + n; };
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
}

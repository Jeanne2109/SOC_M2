// Noeud n8n "Marquer le doublon" : meme regle et meme IP source deja traitees il y a moins de 10 min.
// L'alerte est quand meme creee (tracabilite) mais sans appel a l'IA : moins de bruit et quota gratuit preserve.
const ctx = $('Score et contexte').first().json;
const a = ctx.thehive;
return [{ json: { thehive: Object.assign({}, a, {
  tags: (a.tags || []).concat(['ia:doublon']),
  description: a.description + '\n\n**Doublon** : meme regle et meme IP source deja traitees a ' + ctx.precedent +
    ' (moins de 10 min). Voir l alerte precedente pour l analyse IA.'
}) } }];

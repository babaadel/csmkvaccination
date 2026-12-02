# Outils de déploiement – Suivi vaccination Kankossa
# أدوات النشر – متابعة التلقيح – كنكوصة

## Les deux environnements / البيئتان

| | Test (essais) | Production (réel) |
|---|---|---|
| **Site** | GitHub Pages (ce dépôt, branche `main`) | Cloudflare, compte du propriétaire |
| **Firebase** | projet `csmkvaccination` | projet `csmkvaccinations` (avec **s**) |
| **Données** | fictives | réelles |
| **Configuration** | dans `index.html` (`const cfg=…`) | `tools/owner-config.json` |

Le code de `main` pointe vers le projet **de test**. Le paquet de production est fabriqué
à partir de `main`, avec la configuration du propriétaire à la place.

## Mettre à jour la production / تحديث الموقع الحيّ

1. Les modifications sont d'abord fusionnées dans `main` : le **site de test** se met à jour ; on l'essaie avec des données fictives.
2. Quand c'est validé, depuis la racine du dépôt :
   ```
   git fetch origin
   python3 tools/build-owner-package.py --ref origin/main
   ```
3. Le script crée `dist/<version>/` avec :
   - `site-a-deployer.zip` → **à envoyer à Cloudflare** : projet → *New deployment* → envoyer le ZIP → *Deploy*.
   - `code-source.zip` → copie de sauvegarde du code, à garder chez le propriétaire.
4. Si `firestore.rules` a changé : le **publier dans les deux projets Firebase** (test et production), onglet *Règles* → *Publier*.
5. En cas de problème après un déploiement : Cloudflare → onglet *Deployments* → revenir à la version précédente.

Le script vérifie la configuration (format de la clé, cohérence du nom du projet), remplace
**uniquement** la ligne `const cfg=…` et la version du cache de `sw.js`, et refuse de produire
le paquet si des traces de l'ancien projet restent dans `index.html`. Le dépôt n'est jamais modifié.

## بالعربية

- الكود في فرع `main` يتصل بمشروع **التجربة** (`csmkvaccination`). ويُجهَّز للمالك حزمة من `main` بإعداد مشروعه (`csmkvaccinations`).
- بعد الدمج في `main` يتحدّث **موقع التجربة** على GitHub Pages، فيُجرَّب ببيانات وهمية.
- عند الاعتماد: `python3 tools/build-owner-package.py --ref origin/main` ثم يرفع المالك الملف `site-a-deployer.zip` في Cloudflare بزر **New deployment**.
- إذا تغيّر ملف `firestore.rules` فيُنشر في **المشروعين** معاً.
- للرجوع إلى نسخة سابقة: تبويب **Deployments** في Cloudflare.

## Sécurité / الأمان

`tools/owner-config.json` ne contient que des **identifiants publics** (ils sont de toute façon visibles
dans le site publié). **Ne jamais** y mettre de mot de passe, de jeton ou de clé privée.

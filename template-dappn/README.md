# Template DAPPN — version HTML statique

Extrait du projet Laravel « Plateforme-Web ». HTML/CSS/JS pur (Bootstrap 5 + Bootstrap Icons),
sans dépendance à un framework. Ouvrez `index.html` dans un navigateur.

## Pages
Espace public (layout vert DAPPN) : index.html, demande.html, suivi.html, a-propos.html
Espace admin (layout sidebar) : dashboard.html, users.html, add-user.html, user-details.html,
create-agent.html, profile.html, charts.html, tables.html, forms.html, components.html,
alerts.html, modals.html, settings.html, blank.html
Authentification : login.html, register.html, forgot-password.html
Erreurs : 404.html, 500.html

## Assets
assets/css/bootstrap.min.css, assets/css/style.css (admin), assets/css/public.css (public)
assets/js/bootstrap.bundle.min.js, assets/js/main.js (sidebar, thème clair/sombre)
assets/vendors/bootstrap-icons, assets/images

## Intégration dans un autre framework
Chaque page = un layout commun (head + navbar/sidebar + footer) + un bloc de contenu.
Le contenu propre à chaque page se trouve dans <main class="dashboard-content"> (admin),
<main class="auth-page"> (auth) ou après la navbar publique. Découpez ces parties en
layout/composants dans votre framework, et remplacez les liens .html par vos routes.
La classe "active" du menu est figée par page : à rendre dynamique selon la route courante.

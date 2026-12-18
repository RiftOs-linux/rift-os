# Passer en direct sur TikTok depuis Rift

Le moyen sûr, c'est **OBS Studio pour Rift** : il capture votre écran, vos
jeux, votre caméra et votre micro, et les envoie à TikTok. L'app de TikTok,
TikTok LIVE Studio, s'installe sur Rift mais n'est pas encore prête (voir la
fin de cette page).

## Ce qu'il faut

- Un compte TikTok autorisé à passer en direct depuis un ordinateur. C'est
  TikTok qui en décide, pas Rift. Les comptes qui le peuvent trouvent
  **LIVE Producer** sur le site de TikTok : il donne une **URL du serveur** et
  une **clé de stream** pour chaque direct.
- **OBS Studio** depuis le Store (Démarrer → Store, cherchez « OBS »). Si vous
  double-cliquez plutôt sur l'installateur Windows d'OBS, Rift vous propose
  d'abord cette version : prenez-la.

## À régler une seule fois

1. Ouvrez OBS Studio. S'il propose son assistant de configuration, choisissez
   de l'optimiser pour le streaming.
2. TikTok est vertical : dans **Paramètres → Vidéo**, mettez la résolution de
   base et de sortie à **1080x1920** (ou 720x1280 sur un PC modeste).
3. Dans **Sources**, appuyez sur **+** et ajoutez ce que vous voulez montrer :
   - **Capture d'écran (PipeWire)** pour un écran ou une fenêtre. Rift demande
     lequel partager ; cochez « Autoriser la restauration » pour ne plus avoir
     la question.
   - **Périphérique de capture vidéo (PipeWire)** pour votre caméra.
   - Votre micro et le son du PC sont déjà dans le **Mélangeur audio**.

## À chaque direct

1. Sur le site de TikTok, ouvrez **LIVE Producer**, remplissez les détails de
   votre direct, et copiez l'**URL du serveur** et la **clé de stream**.
2. Dans OBS : **Paramètres → Stream**, service **Personnalisé...**, collez
   l'URL dans **Serveur** et la clé dans **Clé de stream**, puis **OK**.
3. Appuyez sur **Démarrer le streaming** dans OBS, puis lancez le direct dans
   LIVE Producer.
4. Pour arrêter, terminez le direct dans LIVE Producer, puis appuyez sur
   **Arrêter le streaming** dans OBS.

Ne montrez et ne partagez jamais la clé de stream : quiconque l'a peut
diffuser sur votre compte tant qu'elle ne change pas.

## En cas de problème

- **Capture noire** : retirez la source, ajoutez-la de nouveau, et choisissez
  l'écran ou la fenêtre dans la question de Rift.
- **Direct saccadé** : dans **Paramètres → Sortie**, baissez le débit vidéo
  (par exemple 3000 Kbps), ou la résolution à 720x1280.
- **Pas de son du PC ou du micro** : vérifiez le **Mélangeur audio** d'OBS et
  les réglages du son de Rift.

## TikTok LIVE Studio (l'app de TikTok)

Elle se télécharge depuis la page de TikTok et s'installe d'un double-clic,
comme tout programme Windows. Dans les essais de Rift jusqu'ici, sur une
machine sans carte graphique, elle reste sur son écran de démarrage
(« Preparing your studio… ») et n'atteint pas sa fenêtre de connexion. En
attendant un correctif, utilisez OBS Studio comme ci-dessus. Si elle marche
sur votre PC, dites-le-nous : voir [Signaler un problème](06-signaler-un-probleme.md).

# Food image audit

The dataset contains 46 base dishes and 3,000 menu entries. Menu photos now use explicit base-dish assignments, with 44 distinct, licensed photographs. Regular, Special, Combo and Large variants share their base dish's photo. Paneer Tikka Salad and Sprouts Chaat retain labeled illustrations until suitable licensed photos are found.

## Review notes

- The previous 18 JPEGs were broad stock images, including similar curry, rice and samosa photos. They remain in the repository for reference and are no longer used by the website.
- New photos were selected from Wikimedia Commons and Pexels using each file's description and license. The selected images were viewed in a browser at card proportions. The source descriptions identify the dishes, although regional preparations differ. The coastal thali photo is a general vegetarian thali and the grilled chicken bowl is a Japanese-style bowl.
- The hero retains the existing Unsplash image in WebP format. All served photos are resized WebP files. Menu thumbnails load lazily.
- Restaurant cards and banners use separate cuisine pools. They rotate among relevant dish photos and can repeat across the 120 restaurants. They are not photographs of the actual venues.
- Pizza, burgers and beverages are absent from the current dataset, so no unrelated photos are assigned to them.

## Remaining photography

Obtain licensed photographs of Paneer Tikka Salad and Sprouts Chaat to replace the two illustrations. A verified coastal vegetable thali photo would improve the current general thali match. Unique venue photos would be needed to distinguish every restaurant card.

See [ASSET_CREDITS.md](ASSET_CREDITS.md) for per-image attribution, source and license links. The website also links to the public photo credits page.

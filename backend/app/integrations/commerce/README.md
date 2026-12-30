# commerce

Pulls a store's products so agents can make posts about them (for example "3 ways to style this jacket").

| File | Connect with | Method |
| --- | --- | --- |
| `shopify.py` | shop domain + Admin API access token (custom app, `read_products`) | `products(credentials, first=20)` |
| `woocommerce.py` | site URL + REST API consumer key and secret | `products(credentials, per_page=20)` |

Both return the same shape: `id, title, description, url, image_url, price`. Credentials are saved encrypted through `PUT /api/integrations/{name}/credentials`.

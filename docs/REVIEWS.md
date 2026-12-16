# Product and variant reviews

## How scores work

A review includes a whole number from 1 through 5 and a required comment of 1–2,000 characters after trimming. It belongs to the purchased order line. The product average includes all individual reviews across its variants. Each variant has its own count and average. A product sold without variants uses a null variant ID. A zero count means there is no score yet.

The account must own a paid order with positive quantity and a status of processing, confirmed, packed, shipped, delivered or completed. The API checks this again when saving. A variant must be active and belong to the requested product. A buyer who owns several options can review each one once. Buying the same option twice does not grant a second review. There are no customer edit or delete endpoints.

## API

All paths below are relative to `/api/v1/products/{slug}`.

| Request | Access | Result |
| --- | --- | --- |
| GET `/reviews` | Public | Six reviews per page, newest first. Optional `page` starts at 1. Optional `variant_id` filters by UUID. |
| GET `/reviews/eligibility` | Signed in | Private lists of purchased and reviewed option IDs. A null entry represents the base product. |
| POST `/reviews` | Verified buyer | Saves the rating and comment, invalidates the catalog cache and returns the review ID with status 201. |

For a product sold without variants, send a JSON body like this.

```json
{"rating":4,"comment":"The controls are easy to read."}
```

For a variant, include the `variant_id` UUID from the product response. The server obtains the user and order line from the session and database. It rejects anonymous, ineligible, duplicate and malformed submissions with 401, 403, 409 and 422 respectively. Public listings contain the review ID, date, stars, comment, variant ID and variant title. They omit account and order information. The UI displays comments as plain text.

## Checking the feature

In the full store, sign in with an account that owns an eligible order. Open the purchased option and select **Write a review**. Submit a star rating with a comment. Reload the page, then open the same link in a signed-out browser. Both sessions should see the review and neither should show a form for that option. Check the other variant filters and copy a different option's link to verify it opens the intended selection.

Automated coverage lives in `backend/tests/integration/test_verified_reviews.py` and `frontend/tests/e2e/reviews.spec.ts`. Demo reviews are local examples only. Seeding the full catalog does not create customer reviews or paid orders.

title: Shopify backup: how to back up your shop
short: Shopify backup
h1: Shopify backup: what you should back up yourself, and how
desc: Shopify keeps the platform running; what is in your shop is best backed up by you. Three ways to back up, what a CSV export leaves out, and how to recognise a good backup.
lead: A deleted product, an import gone wrong, an app that tidies up too thoroughly: for the platform that is no outage, for your shop it is. This is how to prepare.
---
## Who backs up what?

Shopify runs the platform and keeps it working. What is in your shop is yours to manage: if someone on the team deletes a product, an import overwrites the prices or an app tidies up too thoroughly, the platform sees a change, not an outage. Shopify’s own help therefore describes how to back up your shop yourself, and names three ways.

## Three ways Shopify itself names

- **CSV export.** Products, customers, orders, gift card codes, discount codes and financial data can be exported from the admin as a file.
- **Download the theme.** You can download your shop’s theme from the admin.
- **A backup app** from the Shopify App Store.

You can read it in the [Shopify help](https://help.shopify.com/en/manual/shopify-admin/duplicate-store).

## What a CSV export leaves out

An export is better than nothing, but it is not a complete backup. According to Shopify’s help, the product export contains neither the products’ images nor the collections they belong to. On import, Shopify fetches images only if they can still be reached at a public address. A faulty import can overwrite existing products with wrong data that cannot be recovered. And pages, blog posts and menus are in none of these files.

## How to recognise a good backup

- **Daily, and by itself.** A backup someone has to remember is missing on exactly the day it is needed.
- **Somewhere else.** The copy sits on separate storage, not in the shop itself.
- **Complete.** Products with images, collections, customers, orders, pages and the theme.
- **Several versions.** If a mistake is noticed only after a week, only a copy from before it helps.
- **Restore tested.** A backup only counts once it has been restored, ideally into a test shop.

## How we do it

We run exactly this for a Shopify shop: a copy of the shop’s data to separate storage every day, with a restore that has been tested. We set up the same for your shop; more under [Security & backups](svc:security-and-backups). We hold no security certification and do not claim one.

## What you can do yourself today

- export products, customers and orders as CSV and keep the files outside the shop
- download the theme before anyone works on it
- export first before every large import
- check who on the team may delete, and who really needs to

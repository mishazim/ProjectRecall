# RecipeBox — design notes

Invented sample notes for the public demo and eval.

## What it does

Stores family recipes, scales ingredient amounts and builds a shopping list for the week.

## Stack

FastAPI with SQLite and htmx. A single-page app was rejected as too much machinery for
four users.

## Search

Recipe search uses SQLite FTS5 with the trigram tokenizer, so "tomat" finds "tomatoes".
Plain LIKE queries took 300 ms once there were 2,400 recipes.

## Importing

Recipes are imported from web pages by reading schema.org JSON-LD. About one site in five
has none, and those are pasted in by hand.

## Unit conversion

Amounts are stored in metric. Cups are converted per ingredient, because a cup of flour is
120 g and a cup of sugar is 200 g.

## Deployment

Runs on the home server in a container. The database is copied to cloud storage with
Litestream.

## Rejected ideas

- Nutrition calculation: ingredient databases disagree too much to be trusted.
- Meal-kit ordering links.

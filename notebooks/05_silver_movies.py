# Databricks notebook source
# MAGIC %pip install pymongo pyyaml

# COMMAND ----------

from src.config import load_collections, load_settings
from src.silver import publish_movies

settings = load_settings()
source = next(item["destino"] for item in load_collections() if item["collection"] == "movies")
dbutils.widgets.text("source_bronze", source)
dbutils.widgets.text("silver_schema", settings["silver_schema"])
target = dbutils.widgets.get("silver_schema")
publish_movies(spark, dbutils.widgets.get("source_bronze"), target)

print(f"Total de filmes na Silver: {spark.table(f'{target}.movies').count()}")

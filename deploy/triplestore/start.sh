#!/bin/sh
# Starts GeoSPARQL Fuseki read-only, in memory, with RDFS inference over the course
# ontology. The materialised graph is optional: before deploy/kg/load-reference.sh
# has run once, the store holds only the ontology and the vocabularies.
set -eu

FILES=/kg/ontology.ttl,/kg/facts.ttl
if [ -s /graph/kg-materialized.ttl ]; then
  FILES="$FILES,/graph/kg-materialized.ttl"
else
  echo "WARN: /graph/kg-materialized.ttl not found — run deploy/kg/load-reference.sh" >&2
fi

# --update is a switch and stays off: SPARQL Update is not offered. --loopback takes
# a value; false lets the API container reach the server on the private network.
exec java ${JAVA_OPTS:--Xmx1g} -jar /opt/fuseki/jena-fuseki-geosparql.jar \
  --port 3030 --dataset ds --loopback false \
  --inference --rdf_file "$FILES"

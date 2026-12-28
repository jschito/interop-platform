# syntax=docker/dockerfile:1.7
# Apache Jena Fuseki with the GeoSPARQL extension: the materialised copy of the
# knowledge graph, for comparing a triple store with Ontop's virtual graph. The jar
# comes from Maven Central and is pinned by checksum; its SHA-1 was compared with
# the one Maven Central publishes.
FROM eclipse-temurin:21.0.12.1_1-jre-noble

ARG JENA_VERSION=6.3.0
ADD --checksum=sha256:2664d3f159733978fb3ee97c6bb977a9ae894925c74ec06d443eea3bc4b545aa \
    https://repo1.maven.org/maven2/org/apache/jena/jena-fuseki-geosparql/${JENA_VERSION}/jena-fuseki-geosparql-${JENA_VERSION}.jar \
    /opt/fuseki/jena-fuseki-geosparql.jar
COPY start.sh /opt/fuseki/start.sh

RUN chmod 0644 /opt/fuseki/jena-fuseki-geosparql.jar \
 && chmod 0755 /opt/fuseki/start.sh \
 && useradd --system --uid 10002 --home-dir /opt/fuseki --shell /usr/sbin/nologin fuseki
USER fuseki
WORKDIR /opt/fuseki
EXPOSE 3030
ENTRYPOINT ["/opt/fuseki/start.sh"]

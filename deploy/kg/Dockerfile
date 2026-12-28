# syntax=docker/dockerfile:1.7
# Ontop (virtual knowledge graph) with the PostgreSQL JDBC driver, which the
# official image does not ship. The driver comes from Maven Central and is pinned
# by checksum; its SHA-1 was compared with the one Maven Central publishes.
FROM ontop/ontop:5.5.0

# The directory is created first and explicitly 0755: when ADD creates it, newer
# BuildKit versions give it the --chmod of the file (0644, no search bit), and then
# nobody — not even the ontop user — can open the driver. --chmod=0644 on the file
# itself because ADD from a URL leaves it at 0600, and the materialisation in
# load-reference.sh runs as the calling host user, not as ontop.
USER root
RUN install -d -o ontop -g ontop -m 0755 /opt/ontop/jdbc
ADD --chown=ontop:ontop --chmod=0644 \
    --checksum=sha256:9776fca62dfc84f312d5c1aff9791f6f3cf56d518a8eca4a3a8dca7a95ef8881 \
    https://repo1.maven.org/maven2/org/postgresql/postgresql/42.7.15/postgresql-42.7.15.jar \
    /opt/ontop/jdbc/postgresql-42.7.15.jar
USER ontop

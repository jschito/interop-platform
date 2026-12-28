# db-gate: opens and closes the published database port with the course calendar.
# See gate.sh for what it does and, as importantly, what it leaves alone.
# Deliberately tiny: a shell, iptables, curl and jq.
FROM alpine:3.20

RUN apk add --no-cache iptables curl jq ca-certificates

COPY gate.sh /usr/local/bin/db-gate
# A Windows checkout can give the script CRLF line endings, which a shell reads as
# part of every command. .gitattributes prevents that; this makes sure of it.
RUN sed -i 's/\r$//' /usr/local/bin/db-gate && chmod 0755 /usr/local/bin/db-gate

ENTRYPOINT ["/usr/local/bin/db-gate"]

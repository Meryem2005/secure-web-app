FROM alpine:3.20
RUN apk add --no-cache iptables iptables-legacy
COPY rules.sh /rules.sh
RUN chmod +x /rules.sh
CMD ["/rules.sh"]
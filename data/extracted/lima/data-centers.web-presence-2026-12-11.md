# Lima — developer web presence: measurement log, 2026-12-11

The raw observations behind `data-centers.md` §2, "Public web presence (measured 2026-12-11)".
Run 2026-12-11 between 16:20 and 16:50 UTC with stock macOS tools (`dig`, `whois`, `curl`,
`traceroute`), plus Team Cymru's IP-to-ASN DNS service for hop ownership. Every block below is
reproducible. It shows what the network answered **on that date**, not a permanent fact. DNS,
hosting and CDN edges change without notice, and a re-run from another network will reach
different edges.

⚠️ **Tracer-side redaction.** Hops inside the tracer's own access network (the home gateway and
the carrier's private core, before the first public exchange) are replaced with
`[tracer access network]`. They describe the person tracing, not the target, and the register
draws no conclusion from them.

## DNS

```text
$ dig +short allencountydatacenter.com A
216.150.1.1
216.150.16.1
$ dig +short allencountydatacenter.com NS
chris.ns.cloudflare.com.
bethany.ns.cloudflare.com.
$ dig +short www.allencountydatacenter.com
bc276f0a11922532.vercel-dns-016.com.
216.150.16.1
216.150.1.1
$ dig +short allencountydatacenter.com AAAA        # (none)
$ dig +short allencountydatacenter.com MX          # (none)
$ dig +short allencountydatacenter.com TXT
"google-site-verification=F7eiUEoPixbGaOg63dWfbUz5-DraJ_8T594Wz1iBqNw"
$ dig +short media.allencountydatacenter.com A
172.67.133.111
104.21.13.237
$ dig +short media.allencountydatacenter.com AAAA
2606:4700:3036::ac43:856f
2606:4700:3033::6815:ded
$ dig +short projectspade-missouri.com A
13.89.232.46
```

## Registration (whois, excerpt)

```text
$ whois allencountydatacenter.com
Creation Date: 2026-03-13T15:19:10Z
Registrar: Cloudflare, Inc.
Registrant Organization: DATA REDACTED
Registrant State/Province: VA
Registrant Country: US
Name Server: bethany.ns.cloudflare.com
Name Server: chris.ns.cloudflare.com
```

## HTTP

```text
$ curl -sSL -D - https://allencountydatacenter.com/        # header excerpt
HTTP/2 307
date: Fri, 11 Dec 2026 16:22:05 GMT
location: https://www.allencountydatacenter.com/
server: Vercel
x-vercel-id: cle1::4fpqt-1797006125444-aa0620b1ea16

HTTP/2 200
date: Fri, 11 Dec 2026 16:22:06 GMT
server: Vercel
x-vercel-id: cle1::6tdh9-1797006125989-311deecbee1f
<title>Allen County Data Center</title>
<meta name="description" content="Allen County Data Center is a data center campus in Allen County, Ohio"/>

$ curl -4 -s https://media.allencountydatacenter.com/cdn-cgi/trace | grep colo
colo=CMH
$ curl -6 -s https://media.allencountydatacenter.com/cdn-cgi/trace | grep colo
colo=DFW

$ curl -sSI https://www.projectspade-missouri.com/          # header excerpt
server: Microsoft-IIS/10.0
x-powered-by: Next.js
x-powered-by: ASP.NET
```

From the 200 response body: the contact address `ohio-data-centers@google.com`, and an icon
reference to `projectspade-missouri.com/icon.svg`. The site's project claims quoted in the
register (§2) were read from the same response body.

## Traceroute (ICMP, `traceroute -n -I`)

```text
to 216.150.1.1 (www, Vercel)
 1-10  [tracer access network]
11-19  * * *
20  216.150.1.1  38.642 ms  40.269 ms  39.742 ms

to 216.150.16.1 (www, Vercel)
 1-11  [tracer access network]
12-20  * * *
21  216.150.16.1  58.483 ms  53.495 ms  66.358 ms

to 104.21.13.237 (media., Cloudflare)
 1-9   [tracer access network]
10  * *
11  209.124.52.26  79.752 ms  50.447 ms
12  104.21.13.237  34.488 ms  41.270 ms

to 13.89.232.46 (projectspade-missouri.com, Azure)
 1-10  [tracer access network]
11  * 209.124.52.65  51.757 ms
12  * 51.10.18.245  75.697 ms
13-15  * *
16  104.44.54.104  59.086 ms  58.880 ms
17-30  * *
```

A UDP trace to 216.150.1.1 went dark after the access network and never reached the target.
TCP/443 tracing needs root and was not run.

## Hop ownership (Team Cymru `origin.asn.cymru.com`, plus reverse DNS)

```text
216.150.1.1    AS16509  216.150.1.0/24   AMAZON-02 - Amazon.com, Inc., US     ptr=(none)
216.150.16.1   AS16509  216.150.16.0/24  AMAZON-02 - Amazon.com, Inc., US     ptr=(none)
209.124.52.26  AS12129  209.124.32.0/19  123NET - 123.Net, Inc., US           ptr=static.det-ix.net.
209.124.52.65  AS12129  209.124.52.0/23  123NET - 123.Net, Inc., US           ptr=static.det-ix.net.
104.21.13.237  AS13335  104.21.0.0/19    CLOUDFLARENET - Cloudflare, Inc., US ptr=(none)
51.10.18.245   AS8075   51.10.0.0/15     MICROSOFT-CORP-MSN-AS-BLOCK          ptr=be29.rwa01.chi10.ntwk.msn.net.
104.44.54.104  AS8075   104.40.0.0/13    MICROSOFT-CORP-MSN-AS-BLOCK          ptr=po1011.rwa03.dsm10.ntwk.msn.net.
13.89.232.46   AS8075   13.64.0.0/11     MICROSOFT-CORP-MSN-AS-BLOCK          ptr=mntechprodapp1.centralus.cloudapp.azure.com.
```

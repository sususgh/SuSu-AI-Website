# Automatic DNS and HTTPS protection

SuSu AI applies the following protections automatically at the website edge. No visitor-facing toggle is required.

## HTTPS protection

- Plain HTTP requests are redirected to the same URL over HTTPS (308), except local development hosts.
- HTTPS responses include HSTS with a one-year max-age for the current host.
- The Content-Security-Policy upgrades insecure subresource URLs and blocks mixed content.
- The browser's normal TLS certificate and hostname validation remains mandatory. The site must never retry an invalid HTTPS connection over HTTP.

## DNS protection: scope and limits

A web page cannot change the visitor's operating-system or browser DNS resolver, intercept DNS packets, or repair a poisoned DNS answer before the browser connects to the site. If DNS poisoning prevents the initial hostname lookup, the page and its JavaScript never load.

For the SuSu AI origin and its own backend, keep DNS under a trusted authoritative provider and use Cloudflare's edge/Worker routing where possible. Backend DNS resilience must be implemented at the server/Worker integration layer and must not accept arbitrary resolver answers without validation.

Client-side DNS-over-HTTPS probing, if added later, can only compare resolver answers and report inconsistencies. It cannot replace the browser's active resolver or guarantee that the connection will use the compared answer. CDN geolocation and split-horizon answers can legitimately differ, so a mismatch is a warning signal, not proof of poisoning.


For a custom domain hosted on Cloudflare DNS, enable DNSSEC in the zone and publish the exact DS record at the registrar when the registrar supports it. DNSSEC provides DNS data integrity/authentication for validating resolvers; it does not prevent denial of service, guarantee that every ISP resolver validates DNSSEC, or replace a secure client resolver. Do not enable DNSSEC until the registrar DS values can be entered correctly, because a mismatched DS can make the domain fail to resolve.

## HTTPS interception detection

A browser page cannot inspect the full TLS certificate chain or reliably identify a network device that intercepted the TLS handshake. The browser rejects invalid certificates before page code runs. SuSu AI must not offer a certificate-warning bypass, downgrade to HTTP, or tell users to ignore browser certificate errors.

## Environment-aware behavior

The edge enforces HTTPS for all public requests. Browser security controls upgrade HTTP subresources and block mixed content. Future regional adaptation may tune diagnostics and endpoint selection, but must not weaken TLS validation or switch to untrusted DNS/HTTP fallbacks.

## Validation checklist

- HTTP request returns a 308 redirect to the same HTTPS URL.
- HTTPS page response includes Strict-Transport-Security.
- HTTPS page response includes Content-Security-Policy with upgrade-insecure-requests and block-all-mixed-content.
- Login, OAuth popup flows, API calls, and all first-party assets are tested after rollout.
- A DNS resolver discrepancy is reported as inconclusive; it is not automatically labeled a confirmed attack.

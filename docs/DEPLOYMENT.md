# Deployment: repo → live HTTPS PWA

This repo runs fully local with zero setup: `node backend/server/server.js`
and open `frontend/index.html`. Going public requires four things only
you can do — none of them can be faked or skipped:

## 1. Own a domain
Register one from any registrar. GitSovereign has no opinion on which —
that's your call, and this repo never phones home to check.

## 2. Point DNS at your server
Add an `A`/`AAAA` record for your domain to the IP of the machine running
this stack. This is what makes "authenticate with legitimate DNS" real —
a certificate authority will only issue you a cert once DNS actually
resolves to a server you control.

## 3. Issue a real TLS certificate
Two options, both legitimate:
- **Public CA (recommended to start):** run Certbot (Let's Encrypt) against
  the domain once DNS resolves. Free, automated renewal, trusted by every
  browser.
- **Your own CA:** generate a root + intermediate CA, issue your own leaf
  certs. Browsers won't trust it by default (you'd need to install your
  root cert on each client device) — appropriate for a closed fleet of
  owner-controlled devices, not a public site.

Either way, drop the resulting cert/key paths into
`transport/tls/tls-config.yaml` and `deploy/nginx/gitsovereign.conf`.

## 4. Run it
```bash
# backend
node backend/server/server.js

# reverse proxy (real HTTPS termination)
sudo cp deploy/nginx/gitsovereign.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/gitsovereign.conf /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

At that point the PWA is installable (real `manifest.json` + service
worker already in place), served over real TLS, on a domain you own.

## What "SOC2" actually means here
GitSovereign doesn't ship a SOC2 certificate — no software repository can;
SOC2 is an audit of an *organization's* controls over time, performed by
a licensed third-party auditor, not a property of code. What this repo
gives you is the evidence trail a SOC2 audit would ask for: append-only
authorization logs (`backend/evidence/`), explicit access control
(`backend/policy/`), and TLS configuration as reviewable config rather
than buried defaults. If you're pursuing an actual SOC2 report, this is
the technical control layer an auditor would examine — the audit itself
is a separate, real-world process with a real auditor.

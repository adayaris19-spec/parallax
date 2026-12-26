# Switching Parallax's emails to the real domain

Until this is done, the `digest` function sends from Resend's test sender, and **only to the owner's contact address**. Everyone else is counted as "held" and gets nothing.

When parallaxprogress.com is bought:

1. **Resend:** Domains → Add domain → `parallaxprogress.com`. Add the DNS records Resend shows (SPF, DKIM, and an MX for bounces) at the domain registrar, then wait until Resend says "Verified". The free plan allows 3 domains.
2. **Supabase:** Edge Functions → Secrets → add `EMAIL_DOMAIN` = `parallaxprogress.com`. This is the one switch. The sender becomes `Parallax <hello@parallaxprogress.com>`, and every opted-in account gets the weekly email. Plus members with alerts on get alert emails.
3. **Optional:** add a `DIGEST_ADDRESS` secret with a postal address for the email footer (US anti-spam law asks for one in marketing email).
4. **Check:** run the `digest` test action (`{"action":"test","kind":"weekly"}`). It should arrive from hello@parallaxprogress.com.

To pause sending to everyone again, delete `EMAIL_DOMAIN`.

**Resend free plan:** 100 emails a day, 3,000 a month. Each run sends at most `EMAILS_PER_RUN` (default 90), and the Monday catch-up run sends the rest. If readers grow past about 90 (or 4.3 × readers + 30 × alert users passes 3,000 a month), spread the Monday send over several days or move to Resend Pro ($20/month for 50,000).

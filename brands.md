# Brands

Which brand a piece of work is for, and what follows from that. `hooks/brand.py` reads the table at every session start (and after a compaction) and names the brand in one line; the lead puts that brand first in every worker brief. When the line says the brand is unknown, or the user's words name another brand, the grill's first question settles it.

**How a session's brand is found**, first match wins:
1. **Folder words:** the session's folder path, lower-cased, contains one of the row's words. Words from two brands in one path: unknown.
2. **Account:** the signed-in claude.ai organisation is the row's account, and that account's default is the row.
3. Otherwise unknown.

| Brand | Folder words | Account default | Truth from | Use | Never use |
|---|---|---|---|---|---|
| Brand B | `brand-b` | | `brands/brand-b/claims.md` (example path; write your own) | your brand's own skills, named in its skill's description | every other brand's skills |

The example row is a placeholder. Replace it with your own brands; a brand's account id goes in the account column once you have one.

A new brand gets a row here first, then its skills; a brand skill's description names its brand.

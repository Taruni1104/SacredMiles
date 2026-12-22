# SacredMiles Destination Source Register

**Status:** Editorial work queue; no destination is marked source-verified.

The classifications below are provisional. Existing short descriptions are
legacy catalogue text, not independently verified editorial content. Do not
populate visitor, travel, history, tradition, or image-credit fields until a
source is checked and the specific supported claims are recorded.

| ID | Destination | Provisional site type | Primary source(s) | Review status |
|---|---|---|---|---|
| `kashi` | Kashi Vishwanath (Varanasi) | Hindu temple | Pending source research | Needs review |
| `sarnath` | Sarnath | Buddhist site | Pending source research | Needs review |
| `ayodhya` | Ram Janmabhoomi (Ayodhya) | Hindu temple | Pending source research | Needs review |
| `mathura` | Krishna Janmabhoomi (Mathura) | Hindu temple | Pending source research | Needs review |
| `haridwar` | Har Ki Pauri (Haridwar) | Ghat | Pending source research | Needs review |
| `rishikesh` | Rishikesh | Spiritual destination | Pending source research | Needs review |
| `kedarnath` | Kedarnath | Hindu temple | Pending source research | Needs review |
| `puri` | Jagannath Temple (Puri) | Hindu temple | Pending source research | Needs review |
| `konark` | Sun Temple (Konark) | Heritage temple | Pending source research | Needs review |
| `rameswaram` | Ramanathaswamy (Rameswaram) | Hindu temple | Pending source research | Needs review |
| `madurai` | Meenakshi Amman (Madurai) | Hindu temple | Pending source research | Needs review |
| `kanyakumari` | Vivekananda Rock (Kanyakumari) | Memorial | Pending source research | Needs review |
| `tirupati` | Tirumala Venkateswara (Tirupati) | Hindu temple | Pending source research | Needs review |
| `srisailam` | Mallikarjuna (Srisailam) | Hindu temple | Pending source research | Needs review |
| `shirdi` | Sai Baba Temple (Shirdi) | Hindu temple | Pending source research | Needs review |
| `trimbakeshwar` | Trimbakeshwar | Hindu temple | Pending source research | Needs review |
| `dwarka` | Dwarkadhish (Dwarka) | Hindu temple | Pending source research | Needs review |
| `somnath` | Somnath | Hindu temple | Pending source research | Needs review |
| `padmanabhaswamy` | Padmanabhaswamy Temple (Thiruvananthapuram) | Hindu temple | Pending source research | Needs review |
| `guruvayur` | Guruvayur Temple | Hindu temple | Pending source research | Needs review |
| `hampi` | Virupaksha Temple (Hampi) | Heritage temple | Pending source research | Needs review |
| `mysore` | Mysore Palace | Palace | Pending source research | Needs review |
| `udupi` | Udupi Sri Krishna Matha | Hindu temple | Pending source research | Needs review |
| `pushkar` | Brahma Temple (Pushkar) | Hindu temple | Pending source research | Needs review |
| `jaipur` | Birla Mandir (Jaipur) | Hindu temple | Pending source research | Needs review |
| `udaipur` | City Palace (Udaipur) | Palace | Pending source research | Needs review |
| `mahakaleshwar` | Mahakaleshwar (Ujjain) | Hindu temple | Pending source research | Needs review |
| `khajuraho` | Khajuraho Group of Monuments | Heritage complex | Pending source research | Needs review |
| `kalighat` | Kalighat Kali Temple (Kolkata) | Hindu temple | Pending source research | Needs review |
| `dakshineswar` | Dakshineswar Kali Temple | Hindu temple | Pending source research | Needs review |
| `goldentemple` | Golden Temple (Amritsar) | Sikh gurdwara | Pending source research | Needs review |
| `vaishnodevi` | Vaishno Devi (Katra) | Hindu shrine | Pending source research | Needs review |
| `kamakhya` | Kamakhya Temple (Guwahati) | Hindu temple | Pending source research | Needs review |
| `basilica` | Basilica of Bom Jesus | Christian basilica | Pending source research | Needs review |
| `shantadurga` | Shanta Durga Temple | Hindu temple | Pending source research | Needs review |

## Evidence requirements

For each claim, record the source URL, publisher/authority, access date, the
exact claim it supports, and whether it is official/primary or secondary.
Prefer the site's governing trust or religious institution, the Archaeological
Survey of India, relevant government tourism sources, and UNESCO for World
Heritage claims. Distinguish documented history from belief, legend, and living
tradition. Record visitor guidance only from current official sources. Images
need separate rights and attribution review.

Each source entry should include `id`, `title`, `url`, `publisher`,
`authorityType`, `accessedAt`, and `claimsSupported`.

The content API uses `sources`, `verification.status`, and `verification.reviewedAt`
fields. Until evidence is checked, use an empty source list and retain
`needs_review`; never infer verification from a completed field or a
provisional taxonomy label.

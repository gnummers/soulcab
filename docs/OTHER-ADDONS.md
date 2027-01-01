# Wuber-based projects and other ride addons

Checked on 31 December 2026.

Most Wuber forks already share one pool with Soulcab, because they kept Wuber's messages and channels. Two things still split it: Wyft's extra channels, and addons that chose a network of their own.

## What Soulcab does about it

Since 1.0.0:

1. **Every fare counts, free rides too.** Wuber hides fares under 1g and drops those under 50s; Wyft, Wride, Wabify and Hailstone allow them, and Soulcab shows them all. A Soulcab driver who goes under 1g is told that riders with the original Wuber won't see the fare.
2. **Ride adverts in chat are read, whoever posts them.** `[Hailstone]` counts like `[Soulcab]` and `[Wuber]` (`W.HasAdvertTag`): its drivers are on the shared network, so they can be booked. A driver whose addon has a network of its own (`[Wlyft]`, OpenSummons' "WTS Summon to ...") or who types the line stands in "Heard in chat", with a whisper and no booking (`Net/Heard.lua`, `DR.SellerLine`). Azeroth Taxi's adverts name no offer or price, so they are not listed.
3. **It waits for every fork it knows, not only Wuber.** Two addons on the `WUBER` prefix would both answer for one character. Soulcab knows them by the names of their folders (`W.SAME_NETWORK` in `Core/Registry.lua`), says which one runs, and switches off that one only. WAXI, WinDrive, Waymo, BetterWuber and Wyft - Free Market are not in that list yet: their folder names were not checked.
4. **It leaves field 36 of the driver message alone.** Warmo uses it for a gift item.

Later:

1. **Join Wyft's channels as well as Wuber's.** Wyft speaks on both today, so Soulcab hears it only while Wuber's channels work. Warmo has written this in `Net/Wyft.lua` (GPL-3.0); it can be adapted with credit.
2. **Don't start another separate network.** Anything only Soulcab understands stays off Wuber's channels.

## Proposal: one pool for all of them

> **This is a proposal. No author of another addon has agreed to it yet, and nobody speaks for them here.** Moose wrote it down so that there is something to talk about.

Every addon keeps its own name and look, and all of them share one pool of drivers and riders. Most already use Wuber's messages, so the work is to stop them drifting apart and to connect the few that left.

### The plan, in order

1. **Soulcab goes first.** It shows every fare, reads the other addons' adverts, and never switches off the wrong addon. That is version 1.0.0.
2. **After Soulcab is released on CurseForge, ask the authors whose choices decide whether there is one pool:** Wyft, Warmo, Hailstone, WarDash, OpenSummons and Wlyft.
3. **Agree on one short description of the shared messages.** The proposal below is the starting point. It changes with the authors' answers, then goes in Soulcab's documents where every author can link to it.
4. **Test pairs in the game.** One driver and one rider on different addons book a ride both ways. Start with Soulcab and the original Wuber, then Wyft, Hailstone and Warmo.
5. **Join Wyft's channels in Soulcab.** Warmo already does this and its code is GPL-3.0, so Soulcab can build on it with credit.
6. **Ask the remaining authors** with the agreed description, so they get something finished instead of an open question.

The original Wuber stays the fixed point. Its players may never update, so nothing in the agreement may need a change to Wuber.

### The proposed agreement

Six rules keep the pool together. Each one is already followed by at least one addon, except the shared field list.

| Subject | Rule | Where it stands today |
| --- | --- | --- |
| Messages | Keep the prefix `WUBER` and protocol 1. Never change what an existing message or field means. | Followed by the 13 Wuber-based addons whose code was compared. Wlyft renamed the messages, so its players are cut off. |
| Channels | Speak on Wuber's channels, and repeat drivers on Wyft's (`WyftRideH` and so on). | Wyft and Warmo do both. Soulcab uses only Wuber's so far. |
| New fields | Fields 1 to 35 of a driver's message are taken by Wuber, 36 by Warmo's gift, and 37 by Soulcab's crew stations (1.1.0). Claim a new number in a shared list before using it. | No list exists, so two addons could pick the same number. |
| Own extras | Messages only one addon understands stay off the shared channels. | Hailstone does this. |
| Fares | Show every fare a driver sets, including free. Let riders filter. | Wyft allows free rides and Hailstone starts at 1 copper. Soulcab shows every fare. Wuber hides fares under 1g and ignores those under 50s. |
| Chat adverts | Start with the addon's own tag, and include `[Wuber]` in the line if its drivers can be booked over the shared network. | Wuber adds its Book link to any line containing `[Wuber]`. Soulcab's adverts do both. WarDash's have no tag. |

Because Wuber itself won't change, a driver who charges under 1g stays hidden from Wuber's riders whatever the others agree.

## Projects on Wuber's network

Players of these can find and book Soulcab players, and the other way round unless the last column says otherwise. "Code read" means the source was checked; "their page" means only the project's own claim.

| Project | Made from | License | Known from | What to know |
| --- | --- | --- | --- | --- |
| [Wyft](https://github.com/tidewarden/Wyft) (tidewarden) | Wuber 2.9.31 | GPL-3.0 | Code read | Own `Wyft…` channels, and repeats itself on Wuber's. No lowest fare |
| [Wride](https://github.com/EmilGoransson/Wride) | Wyft 1.0.6 | GPL-3.0 | Code read | Same channels as Wyft. No lowest fare. No food |
| [WarDash](https://github.com/mcditchman/WarDash) (Greytone) | Wyft 1.0.3 | GPL-3.0 | Code read | Fares under 50s and Mage portals only on its own `WARDASH` network. Adverts have no tag |
| [Hailstone](https://github.com/L-josh/hailstone) | Wuber 2.9.33 | GPL-3.0 | Code read | Any fare. Portals, paid clickers and ratings only on its own `HAIL` network |
| [Warmo](https://github.com/Shukrat/Warmo) | Wuber 3.0.3 | GPL-3.0 | Code read | Also joins Wyft's channels. Uses field 36 |
| [WarlockExpress](https://github.com/WarlockExpress/WarlockExpress-Addon) | Wuber 4.2.0 | GPL-3.0 | Code read | Copies its messages to its own backup channels |
| [Wabify](https://github.com/JoseValencia125/wabify) | Wuber 2.9.31 | GPL-3.0 | Code read | Fares from 1s. Own backup channel |
| [FairFare](https://github.com/morbidjbyrd/FairFare) | Wuber 2.9.33 | GPL-3.0 | Code read | Public adverts removed |
| [FairSummon](https://github.com/andreas-bylund/FairSummon) | Wuber 4.2.0 | GPL-3.0 | Code read | Summons only, no food |
| [WubEx](https://github.com/Sogoten/WubEx) | Wuber 4.2.0 | GPL-3.0 | Code read | Adds Rogue lockpicking on a network of its own |
| [Wuber Reborn](https://github.com/uncle-bone/Wuber) (Uncle Bone) | Wuber 4.2.0 | GPL-3.0 | Code read | Uses Wuber's own folder name, so it replaces Wuber |
| [Hay Summon](https://github.com/haydumb/HaySummon) | Wuber 2.9.28 | GPL-3.0 | Code read | For riders and food buyers only |
| [Guber](https://github.com/GuberAddon/Guber) | Wuber 3.0.3 | GPL-3.0 | Code read | For riders only |
| [WAXI](https://github.com/foggeraddons-source/WAXI) | Wuber 4.2.0 | GPL-3.0 | Their page | Own network too, and plans to drop Wuber's channels later. Mage orders are off |
| [WinDrive](https://www.curseforge.com/wow/addons/windrive-1-click-warlock-summons-summoning-portals) | Wuber 4.2.0 | GPL-3.0 | Their page | No lowest fare. Food comes from its add-on [WinEats](https://www.curseforge.com/wow/addons/wineats-mage-food-water-delivery-conjured-food-add) |
| [Wyft - Free Market](https://www.curseforge.com/wow/addons/wyft-wuber-with-a-free-market) (Unforvegan) | Wuber 2.9.33 | GPL-3.0 | Their page | A different Wyft. Shares the pool on "Open Market", not on "Wyft Only". Lists Warlocks without clickers |
| [Waymo](https://www.curseforge.com/wow/addons/waymo-summoning-app-buy-sell-warlock-summons) (WowsodPro) | Not stated | GPL-3.0 | Their page | Says it uses Wuber's channel and message format |
| [BetterWuber](https://www.curseforge.com/wow/addons/betterwuber) | Wuber | GPL-3.0 | Their page | Only says "synced with Wuber" |

These share the network but none of Wuber's code:

| Project | License | Known from | How it connects |
| --- | --- | --- | --- |
| [OpenSummons](https://github.com/JustBenji/OpenSummons) | MIT | Code read | A hub: Wuber, Wyft, The Summoners Union and its own network, both ways. Sends nothing under 1g to Wuber's network |
| [Succuber](https://github.com/S1ckn3z/Succuber) | All rights reserved | Code read | Its own network plus Wuber's for summons, both ways |
| [Hitchhiker](https://github.com/SideQuest-Guild/hitchhiker) | MIT | Code read | Its riders can find and book Wuber's Warlocks and Mages. Its own sellers reach Wuber's riders only when Wuber is installed too |
| [OneMoreQuest](https://github.com/MadDadVibe/OneMoreQuest) | GPL-3.0 | Code read | A quest addon whose riders can book Wuber and Wyft Warlocks |
| [sWift](https://www.curseforge.com/wow/addons/swift-summons) | All rights reserved | Their page | For riders: collects offers from Wuber, Wyft, Azeroth Taxi, Summon Circle, Wormhole, OpenSummons and others |

Plain copies of Wuber with no work of their own that matters here: Drkhawk/wuber, BeeLazy/wuber and MortenCB/wuber. The Wyft copies by codyharris91 and Odd-Nightsky are older versions of tidewarden's.

## Built from Wuber, but on a separate network

Soulcab can't reach these players unless one side adds support for the other's network.

| Project | License | Known from | Network |
| --- | --- | --- | --- |
| [Wlyft](https://github.com/tysongoulding/Wlyft) | GPL-3.0 | Code read | Wuber 4.2.0 with everything renamed: `WLYFT` prefix, `Wlyft…` channels, `[Wlyft]` tag |
| [Wuber Reboot](https://github.com/AluminumPowder/wuber-reboot) | GPL-3.0 | Code read | `WuberReboot`, with different messages. Says it is separate on purpose |
| [MuberX](https://github.com/Nookyx/muberx) | GPL-3.0 | Code read | `MUBERX`. Mage portals only |
| [Huber](https://github.com/AItrainingforall/Huber) | GPL-3.0 | Code read | `HuberPack…`. Hunters escort riders on foot |
| [Muber Eats](https://www.curseforge.com/wow/addons/muber-eats) (TheCreator86) | GPL-3.0 | Their page | Food and portals. Its network is not stated |
| [Escort Agency](https://www.curseforge.com/wow/addons/escort-agency) | GPL-3.0 | Their page | Hire a bodyguard. Thanks Wuber for its message structure |

Wlyft would be the easiest to bring in, because its messages are Wuber's under another name.

## Other ride and delivery addons

None of these say they use Wuber's code or network. Downloads are CurseForge's totals on 31 December 2026.

| Addon | Offers | License | Downloads |
| --- | --- | --- | --- |
| [Demon Dash](https://www.curseforge.com/wow/addons/demon-dash) | Summons, portals, battleground queues | BSD | 36.7K |
| [Fast Travel Services](https://www.curseforge.com/wow/addons/fast-travel) (The Warlock Union) | Summons | All rights reserved | 9.5K |
| [Azeroth Taxi](https://github.com/PanSamoZlo/azeroth-taxi) | Summons, portals, battleground queues | MIT | 6.5K |
| [Taxi Ride LindaLuna](https://www.curseforge.com/wow/addons/taxi-ride-lindaluna-mage-portal-taxi-portal-seller) | Portals | GPL-3.0 | 4.2K |
| [MUBER Forever](https://www.curseforge.com/wow/addons/muber-portal-taxi-for-mages) | Portals | All rights reserved | 3.8K |
| [Mage Taxi](https://www.curseforge.com/wow/addons/mage-taxi) | Portals, summons | MIT | 2.5K |
| [ForeverTaxi](https://www.curseforge.com/wow/addons/forevertaxi) | Portals from inns | MIT | 2.4K |
| [Uber Summons](https://www.curseforge.com/wow/addons/uber-summons) | Summons, portals | MIT | 1.0K |
| [Wyft](https://www.curseforge.com/wow/addons/wyft) (user_trhc13dzyo0ypqtm) | Summons, food | All rights reserved | 1.0K |
| [Muber](https://www.curseforge.com/wow/addons/muber) (PaxiFixxi) | Portals, food | All rights reserved | 926 |
| [Uber Azeroth](https://www.curseforge.com/wow/addons/uber-azeroth) | Summons, portals | All rights reserved | 203 |
| [Forever UberMancy](https://www.curseforge.com/wow/addons/forever-ubermancy) | Summons, portals | GPL-3.0 | 202 |
| [Port Authority](https://www.curseforge.com/wow/addons/port-authoity) | Summons, portals, food | All rights reserved | 113 |

Smaller ones, or without a download count here:

- **Summons, some with portals or food:** [Wyft by Erzath](https://github.com/Erzath/Wyft) (GPL-3.0; also lockpicking and crafting), [Wyft - Warlock Summons](https://www.curseforge.com/wow/addons/wyft-warlock-summons), [Wyft - Transportation Assistant](https://www.curseforge.com/wow/addons/wyft-transportation-assistant), [Imp My Ride](https://www.curseforge.com/wow/addons/imp-my-ride-taxi-for-wow-summoning-portals-one) (GPL-3.0), [Cluber](https://www.curseforge.com/wow/addons/cluber) (GPL-3.0), [Zuber](https://www.curseforge.com/wow/addons/zuber), [WowUber](https://www.curseforge.com/wow/addons/wowuber), [OpenRitual](https://github.com/npezarro/openritual) (GPL-3.0), [Wormhole](https://github.com/Amryu/Wormhole) (MIT), [Mage Dash](https://github.com/yurikoeth/MageDash), [EverlookDB Summons](https://github.com/quikmn/EverlookDBSummons) (GPL-3.0), [Summon Circle](https://www.curseforge.com/wow/addons/summon-circle), [IHearTheSummons](https://www.curseforge.com/wow/addons/ihearthesummons), [PortMe](https://www.curseforge.com/wow/addons/portme) (MIT), [Taxi Undead Unluck](https://www.curseforge.com/wow/addons/taxi-undead-unluck), [Taxi Please](https://www.curseforge.com/wow/addons/taxi-please) (GPL-3.0), [AzerothRide](https://www.curseforge.com/wow/addons/azerothride-taxi-eats), [YAME Phone](https://www.curseforge.com/wow/addons/yame-phone).
- **Mage portals and food:** [InnPort](https://www.curseforge.com/wow/addons/innport-mage-portals-food-water-delivered-to-your), [Muber Eats by Dotix](https://www.curseforge.com/wow/addons/muber-eats-mage-portal-service-for-ordering-food), [Muber - Travel & Food Network](https://www.curseforge.com/wow/addons/muber-travel-food-network), [PortHub](https://www.curseforge.com/wow/addons/porthub-mage-portals-food-water-enchanting), [ForeverPortaxi](https://www.curseforge.com/wow/addons/foreverportaxi) (MIT), [PortalDelivery](https://www.curseforge.com/wow/addons/portaldelivery) (GPL-3.0).
- **DoorDash-style item delivery:** [WarDash Forever](https://www.curseforge.com/wow/addons/wardash-forever) and [Forever Dash](https://www.curseforge.com/wow/addons/forever-dash) (MIT). WarDash Forever is not the WarDash in the first table. [LockDash](https://www.curseforge.com/wow/addons/lockdash) finds Rogues for lockboxes.

At least seven different addons are called Wyft, so name the author when you mean one. Tools that only help a seller manage customers, such as PortalShop, are left out.

## Extensions for Wuber, and addons that disturb it

Many players will ask whether their extension works with Soulcab. None were tested with it, and any that requires the Wuber addon by name won't load without it.

- **Extensions:** [Portal Press](https://www.curseforge.com/wow/addons/portal-press-ads-for-wuber) (2.1K downloads), [Wuber Driver - Second Phone](https://www.curseforge.com/wow/addons/wuber-driver-second-phone) (2.0K), [Wuber Driver HUD](https://www.curseforge.com/wow/addons/wuber-hud) (530), [Wuber Titan](https://www.curseforge.com/wow/addons/wuber-titan) (519), [Wuber MapGroups](https://github.com/tinect/Wuber_MapGroups) (139), [Wuber Market](https://www.curseforge.com/wow/addons/wuber-market), [Nonpayer Network](https://www.curseforge.com/wow/addons/nonpayer-network-for-wuber), [Crow Post](https://www.curseforge.com/wow/addons/crow-post-forever-wuber-re-skin). [Wtaxi](https://github.com/Yufok1/wtaxi) takes bookings only through an installed Wuber.
- **[Wubern't](https://www.curseforge.com/wow/addons/wubernt)** hides every chat line with `[Wuber]` or `[Wuber Eats]`. Its users won't see Soulcab's adverts while they carry that tag.
- **[Floober](https://github.com/floober-wuber/floober-wuber)** is a prank: it poses as a driver, and some modes keep riders waiting forever. Soulcab should let a rider leave such a ride easily.
- **[WuberPoisoner](https://github.com/kcns88/WuberPoisoner)** has settings for false drivers and for locking a Wuber channel with a password. This is a real reason to have Wyft's channels as a second route.

## Ideas worth borrowing

Soulcab is GPL-3.0-only, so GPL-3.0 and MIT code can be used if the notice stays and the author is credited in `docs/THIRD-PARTY.md`. From an "all rights reserved" addon, take only the general idea and write everything new.

| Idea | Seen in | License | Why it helps Soulcab |
| --- | --- | --- | --- |
| Speak on Wyft's channels too | Warmo, `Net/Wyft.lua`, after Wyft's `Net/Listen.lua` | GPL-3.0 | Keeps the pool together if Wuber's channels fail |
| Find drivers through the channel's member list | Warmo, `Net/Members.lua` | GPL-3.0 | Replaces built-in name lists, and prefers nobody |
| Paid clickers: a Warlock without a crew hires two nearby | Hailstone, `Net/Jobs.lua` | GPL-3.0 | More Warlocks can open |
| Mage portals beside summons | Hailstone, WarDash | GPL-3.0 | The service most rivals have and Wuber never had |
| List Hitchhiker's sellers | WarDash, `Portals/Hitch.lua`; protocol by Hitchhiker | GPL-3.0; MIT | Adds portals and drivers from another pool |
| A hub that connects several networks | OpenSummons, `Adapters/` | MIT | A pattern for Wlyft and other separate networks |
| Earnings by destination | Wyft | GPL-3.0 | Shows drivers where it pays to stand |
| One map pin for several Warlocks, cheapest free one marked | Wride; also Wuber MapGroups | GPL-3.0 | Busy hubs become readable |
| Say why a driver can't take you now | Wride | GPL-3.0 | Fewer failed requests |
| A test that fails if a name or badge changes the order | Hailstone; OpenSummons' `FAIRNESS.md` | GPL-3.0; MIT | Soulcab has the test; a public fairness page would show it |
| Compare messages with the real Wuber automatically | Hay Summon, `tests/compare.py` | GPL-3.0 | Could also run against Wyft and Hailstone |
| Rogue lockpicking | WubEx | GPL-3.0 (from MIT) | A third service for the same riders |
| Offer less than the asking price | Cluber | GPL-3.0 | Only the page was seen, not the code |
| Practice mode with pretend riders and drivers | Imp My Ride | GPL-3.0 | Lets new drivers try it safely. Only the page was seen |
| Alert once when a driver opens for a place | sWift, Zuber | All rights reserved | Idea only |

## How this was checked

- **Code:** the public GitHub repositories were read on 31 December 2026 and compared on message prefix, protocol number, channel names, advert tag, lowest fare and driver message fields. The network projects marked "Code read" use prefix `WUBER` and protocol 1, as Soulcab does. Nothing was tested in the game.
- **Pages:** CurseForge searches for Wuber, Wyft, Muber, summons, portals, taxi, dash, Lyft, delivery and similar words, and each project's page. The WAXI zip was not opened.
- **Wago:** only Wuber, tidewarden's Wyft and WAXI were found there through web search. Its own search page did not open, so Wago may have more.
- **Helper list:** most forks still read the Wuber Helper's file, and so does Soulcab. Hailstone does not, and WinDrive says it does not. A [guide by CIX Gaming](https://cixgaming.com/articles/wow-forever-is-wuber-dead/) says the Helper has been given up, so no pool should depend on it.
- **It will age quickly:** many of these were published or updated within the last two days.

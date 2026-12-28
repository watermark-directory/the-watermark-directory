# Project Apollo Webinar 3, 00:19:30–00:26:00 — a machine reading of the audio

- **Topic:** the community-benefits figures, the schools, and the county sales tax.
- **Why this exists:** YouTube's captions for this stretch (see
  `project-apollo-webinar-3.transcript.md`) garble the county sales-tax passage. This is a second,
  independent machine reading made from the audio itself, to read that passage.
- **Audio:** the webinar's audio track (YouTube `2KJ7WlmPKIM`, format 140, AAC in m4a), fetched
  2026-12-20 with yt-dlp; 38,251,978 bytes, sha256
  `2bbccbf79e717876cbf404c4017ed2ffcd3fc8fa2ab740f3e1cf40d9e0d9bcf2`. The audio is **not shelved**:
  it is the developer's recording, held only long enough to read it. The hash pins which bytes
  were read.
- **Reading:** faster-whisper 1.2.1 (CTranslate2 4.9.4), model `medium.en`, int8 on CPU, beam size
  5, English, no conditioning on previous text. Audio decoded to 16 kHz mono and clipped to
  00:19:30–00:26:00; each segment's stamp is its start in the full recording, to the second.
- **Transcription note:** the model's output as produced, one segment per line. Nothing is
  corrected or added. Whisper smooths stutters and restarts the captions keep (it renders the
  captions' "49 million 49 million dollars" as "$49 million"), so quote the captions where they
  are clear and this reading only where they are not.

> ⚠️ **Machine speech recognition, not checked by a person.** Where this reading and the captions
> agree on a figure, the figure is twice-read by machine, not verified. The speaker's account is
> `[reference]` throughout.

---

> [00:19:30] impressive figures. Can you walk us through the others?
>
> [00:19:34] Sure, these are all estimates which have been shared with city
>
> [00:19:38] leaders. So the city, the schools and the county haven't
>
> [00:19:42] prepared to endorse them and they assume that this
>
> [00:19:46] assumption is that the campus is fully built and
>
> [00:19:48] running. The fixed payments are proposed terms, not approved
>
> [00:19:53] terms to be clear. And they become binding only in the
>
> [00:19:57] development agreement. The electric revenue and the kilowatt hour tax depend on actual use.
>
> [00:20:04] By our estimates the city receives about 4.9 million dollars a year and the city and its
>
> [00:20:12] schools recert excuse me receive more than 50 million dollars over 10 years. And that's in
>
> [00:20:19] addition to the community benefits that we just talked about as well. So wow okay so let's
>
> [00:20:24] start with the city what does the city get what do they actually get out of that the tax money
>
> [00:20:31] dollars that you just mentioned sure we'll go down the list here there's really
>
> [00:20:40] five attributes the first one is a kilowatt hour tax so ohio charges the tax on every
>
> [00:20:47] kilowatt hour of electricity used. When a customer is inside city limits and served by the municipal
>
> [00:20:55] utility that tax goes to the city not the state. We estimate about 1.1 million dollars a year
>
> [00:21:03] an 82 percent increase over what the city collected in 2024. 82 percent increase to repeat
>
> [00:21:11] that number. That kilowatt hour stays local only after annexation and municipal electric service
>
> [00:21:19] which is one of the public approvals still ahead. Utility revenue that includes electric delivery
>
> [00:21:27] water and sewer charges which we estimate to be about 2.1 million dollars a year in electric
>
> [00:21:34] delivery margin plus at least 225,000 each for water and sewer under the proposed minimums
>
> [00:21:43] totaling 450,000 there. A lot of numbers here they're going to be posted and you'll be able to
>
> [00:21:51] spend more time on them and I apologize I'm having to read through these so I don't
>
> [00:21:56] mix up the numbers a large and that includes that that spread helps the fixed cost of the city
>
> [00:22:04] systems. The fourth one is community benefit payments as we talked about that's a half a
>
> [00:22:11] million and these are proposed half a million dollars of public safety safety payment and the
>
> [00:22:17] seven hundred thousand dollar community improvement payment every year for 10 years. So
>
> [00:22:23] So total that up, bottom line, the city's share of property tax is approximately $5
>
> [00:22:31] million a year, a 16% increase over the city's 2024 revenue, excluding purchased
>
> [00:22:39] power and about $49 million over 10 years.
>
> [00:22:44] Awesome.
>
> [00:22:45] I'm going to stay with you for a minute here because we have to address the schools.
>
> [00:22:51] the schools actually receive any of these dollars, any of these taxes, anything?
>
> [00:23:00] Absolutely. There is no abatement and no TIF. So the property tax on the land, the building
>
> [00:23:08] goes to every taxing district on the bill. And in Ohio, the school district usually receives
>
> [00:23:13] the largest share. The county auditor sets that final value. To clarify because people ask,
>
> [00:23:22] in Ohio only land and buildings are taxed. The state stopped taxing business equipment in 2009
>
> [00:23:31] for all businesses. So all of the IT equipment, the servers, the storage,
>
> [00:23:36] the network equipment are not on the property tax bill and we just want to be accurate about
>
> [00:23:43] that right so let's let's go beyond the city the schools um what is the county um you know
>
> [00:23:51] expected to receive as a result so hog lace county and the other taxing districts will
>
> [00:23:57] receive their applicable share of property tax during construction there is no sales tax on
>
> [00:24:04] materials and equipment bought for the project and on the and its it equipment as we talked
>
> [00:24:10] about at the county's 1.5 percent rate we estimate about 17 million dollars on all of the
>
> [00:24:19] it equipment server equipment etc assuming that the state's exemption doesn't apply
>
> [00:24:26] and then a one-time permit tap and connection fees i mentioned right okay um so revenue is
>
> [00:24:34] is just one side of it.
>
> [00:24:37] The other side is, I guess, jobs, right?
>
> [00:24:39] So I'm gonna bring Doug into the job discussion.
>
> [00:24:44] How many jobs do you expect the facility to support
>
> [00:24:48] and what kinds of work will the folks
>
> [00:24:50] be able to do there?
>
> [00:24:52] Yeah, absolutely, great.
>
> [00:24:54] So yeah, so first of all,
>
> [00:24:55] we're committed to hiring locally.
>
> [00:24:56] And the reason we do that is it costs too much money
>
> [00:24:59] to bring folks in from other places.
>
> [00:25:01] Number one, number two,
>
> [00:25:02] Locally, they know the community.
>
> [00:25:04] They know where things are, right?
>
> [00:25:06] They know how to respond to issues.
>
> [00:25:08] So number one, we look for veterans.
>
> [00:25:11] We look for local workforce folks.
>
> [00:25:13] We also have these facilities that run 24 hours a day,
>
> [00:25:16] right, so we have people that are working
>
> [00:25:18] in this facility 24 hours a day.
>
> [00:25:20] We use the local businesses that are in the area
>
> [00:25:22] for construction, even for security.
>
> [00:25:25] We outsource security sometimes.
>
> [00:25:27] HVAC, our contractors, all the way down
>
> [00:25:30] to tech-level support, to basically,
>
> [00:25:33] jobs that don't require a four-year degree.
>
> [00:25:36] Look at myself, right?
>
> [00:25:37] I'm straight out of high school, went in the Marine Corps
>
> [00:25:39] and I depend on other people to have degrees
>
> [00:25:42] in some instances, but here, it doesn't count you out.
>
> [00:25:45] So we love to hire locally
>
> [00:25:49] and support the community that way.
>
> [00:25:50] And it's in our best interest to do so.
>
> [00:25:52] So it also supports, when we bring other contractors in,
>
> [00:25:55] if there's too much work,
>
> [00:25:57] it supports the local community as well.
>
> [00:25:59] the restaurants.

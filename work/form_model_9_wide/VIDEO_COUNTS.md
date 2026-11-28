# Videos used — wide-gate nine-exercise rebuild

Gates: keypoint confidence >= 0.55, frontality 0.05–1.60, unrecorded frontality accepted.
Good videos are fitted. Fault/control/unlabelled videos are evaluation-only.
`T` = training split, `H` = held-out split. Source tags identify the dataset folder.

| Exercise | Good videos (reps) | Fault videos (reps) | Control videos (reps) | Unlabelled |
|---|---:|---:|---:|---:|
| barbell_biceps_curl | 86 (153) | 6 (16) | 1 (1) | 0 (0) |
| bench_press | 55 (95) | 0 (0) | 3 (11) | 0 (0) |
| deadlift | 31 (61) | 1 (1) | 2 (4) | 2 (5) |
| hammer_curl | 58 (137) | 2 (3) | 1 (3) | 1 (7) |
| lat_pulldown | 48 (75) | 3 (15) | 3 (7) | 0 (0) |
| pull_up | 49 (186) | 1 (1) | 3 (13) | 0 (0) |
| push_up | 57 (266) | 2 (4) | 1 (1) | 0 (0) |
| shoulder_press | 36 (105) | 1 (15) | 2 (4) | 0 (0) |
| squat | 72 (171) | 3 (10) | 0 (0) | 0 (0) |

---

## barbell_biceps_curl

Good: 86 videos / 153 reps

  - train      1 reps — data_btc_10s:01502df8-593c-42d0-86ae-7cbd48d8741a.mp4
  - train      1 reps — data_btc_10s:053483c5-05f0-4196-935d-9215435ea6a7.mp4
  - train      1 reps — data_btc_10s:059bbe7c-f364-46ec-a4e3-d952f9b722dc.mp4
  - train      5 reps — data_crawl_10s:084943a8-b17c-4590-8adc-f09f8cedf097.mp4
  - train      3 reps — data_crawl_10s:0d402adf-578c-4c26-ba50-3b28a6f0e648.mp4
  - train      3 reps — data_btc_10s:0e4e1920-cb00-4d3e-bf06-0a5f67a58b8d.mp4
  - train      2 reps — data_crawl_10s:11e3afa6-b27d-44f3-a28d-0fbc156a6c1a.mp4
  - train      1 reps — data_btc_10s:1692398d-235d-42c2-89d8-95e930358ce1.mp4
  - held-out   1 reps — data_btc_10s:177e113c-4f8d-4d86-b7cf-1d83c447782b.mp4
  - train      2 reps — data_crawl_10s:1a3e6f0d-fb99-4e4d-b80f-831c7f38aca9.mp4
  - train      4 reps — data_crawl_10s:1ec78fea-3232-4839-bd88-7d5f095583a8.mp4
  - held-out   2 reps — data_crawl_10s:1f44e3f6-eebe-49a4-a3b6-9a3f0844d2b7.mp4
  - held-out   1 reps — data_crawl_10s:24cc0b40-8a1f-41da-94b9-06c0116c843c.mp4
  - held-out   2 reps — data_crawl_10s:27d82bac-ce83-4f91-a381-c11dd0bf6932.mp4
  - held-out   1 reps — data_crawl_10s:28f48f95-a776-44e5-bd33-9bda6f48d915.mp4
  - train      4 reps — data_crawl_10s:2a5ea5d6-7326-4fec-a42d-444e20f000bd.mp4
  - train      3 reps — data_crawl_10s:2b51f61d-c97c-4fd7-ac92-fa0254ac814a.mp4
  - train      1 reps — data_btc_10s:2f287849-37d1-4f5d-9093-65f639c4871e.mp4
  - train      1 reps — data_btc_10s:2f7882be-3d4e-4161-b7e0-7234113bbec3.mp4
  - held-out   1 reps — data_btc_10s:2fcf73e9-b153-4e78-979b-ed5f0f3b52b5.mp4
  - train      1 reps — data_btc_10s:2fdabb2b-13ff-4470-84b0-fa0611be50cf.mp4
  - train      1 reps — data_btc_10s:32edb2b8-4eab-4bb5-848b-3fbf2b8d8fac.mp4
  - held-out   2 reps — data_crawl_10s:37f7ce09-0215-42f3-ae88-70f749a432f9.mp4
  - train      4 reps — data_crawl_10s:392d594e-fb55-46c9-b6dc-b9a31c21aad0.mp4
  - train      1 reps — data_btc_10s:39c2ff64-02c3-46cd-8fcf-04a1439be8af.mp4
  - train      3 reps — data_crawl_10s:3f034ee8-792b-4646-8746-c0dbbf6e5b50.mp4
  - train      1 reps — data_btc_10s:48cca096-6736-4545-a6b0-59b9f44ef3f0.mp4
  - train      1 reps — data_btc_10s:4d69dc08-6123-4a2c-98df-3dddf71e6d79.mp4
  - train      3 reps — data_crawl_10s:5057d333-1bbb-4a57-84cb-e09e481cb690.mp4
  - train      2 reps — data_crawl_10s:53de2862-24ad-4bb6-91e1-e997eedba2bf.mp4
  - train      1 reps — data_crawl_10s:541a0682-1374-4491-8c92-d597357973f2.mp4
  - train      2 reps — data_crawl_10s:5d74a7d8-d295-4123-9c8e-7bef99cb6f9a.mp4
  - train      2 reps — data_crawl_10s:5ed3a7b8-45ed-442b-b2a4-b647470adcde.mp4
  - train      4 reps — data_crawl_10s:6933f339-2ee5-4e59-9031-8bfee0f6e900.mp4
  - train      1 reps — data_btc_10s:6fcb656d-67ac-4945-916f-0107f1a1b9e9.mp4
  - held-out   1 reps — data_btc_10s:7156beaf-7c2d-4ecc-84f5-b0a510675927.mp4
  - held-out   2 reps — data_crawl_10s:72fb4cb4-ecad-44df-a0e1-5e4f4b581f9e.mp4
  - train      2 reps — data_crawl_10s:7c5dba18-d1f6-44af-a232-45a0baa45853.mp4
  - train      1 reps — data_crawl_10s:7dcb9d8f-c6d3-449e-ae59-5693e001aba7.mp4
  - train      3 reps — data_btc_10s:7e3c732f-cc78-4e91-b07e-1ff07b28b3fe.mp4
  - train      1 reps — data_btc_10s:7f9044f9-a214-4fb9-a93f-bdaa44323e17.mp4
  - held-out   1 reps — data_crawl_10s:7fb88f7d-efac-46d0-847b-bc5dec179961.mp4
  - train      3 reps — data_crawl_10s:82dea7ee-60ad-41e9-9f6d-19bbb3f05b5c.mp4
  - train      2 reps — data_crawl_10s:89b99b36-5491-4bc6-952c-53a67b889b62.mp4
  - train      1 reps — data_crawl_10s:8fd54332-bee9-4398-8f66-ab4b854a3a22.mp4
  - train      4 reps — data_crawl_10s:90dfc1b5-8c27-4203-acae-14e0f5f59a89.mp4
  - train      1 reps — data_btc_10s:9187c88a-47d8-4a6a-a616-09faa3fb4f5e.mp4
  - held-out   3 reps — data_btc_10s:9468a3d1-fbb1-49eb-88b9-0f64dcde0ae3.mp4
  - train      1 reps — data_btc_10s:95cf713d-cbb0-41df-95e1-25f3d97845e1.mp4
  - train      1 reps — data_btc_10s:9990fbbd-321d-46fe-9ff9-869fad15579d.mp4
  - train      1 reps — data_btc_10s:9f2e8dd2-5bc9-47a8-b206-498cb7418c51.mp4
  - train      2 reps — data_crawl_10s:a9421377-8ba5-45bc-a933-c45ebef93359.mp4
  - train      1 reps — data_btc_10s:a972058b-8c3d-49bb-8d45-0d55cc0991ce.mp4
  - held-out   4 reps — data_crawl_10s:a9888f74-50d9-4144-b5c8-905cf284e98f.mp4
  - train      2 reps — data_crawl_10s:ac696ae8-e815-4f5f-bd32-864e2477e3ce.mp4
  - train      1 reps — data_btc_10s:aec3a648-814a-4bcd-a5b3-7e33ad505f8c.mp4
  - train      1 reps — data_btc_10s:b1d7ec37-accc-4268-95fb-0a362f45d820.mp4
  - train      1 reps — data_btc_10s:b412216e-822f-4418-b53d-3d5d1363ffd9.mp4
  - train      3 reps — data_crawl_10s:b93930f1-c8a6-48e9-8c38-23120053eb9e.mp4
  - train      3 reps — data_btc_10s:bd60b326-7ebe-4e06-ab71-918d5b0f1c23.mp4
  - train      2 reps — data_btc_10s:bdf47441-b611-4752-966c-5f0a66dc4683.mp4
  - train      1 reps — data_crawl_10s:c25119e5-2a27-4dde-b1d5-d7a5643c2265.mp4
  - train      1 reps — data_btc_10s:c26def6a-8820-4d95-a871-a2befec2d988.mp4
  - train      1 reps — data_btc_10s:c28a0f3b-c714-4834-848f-4744095db089.mp4
  - held-out   2 reps — data_btc_10s:c9af6ba8-d7bc-4a0b-9049-31c38ceeec45.mp4
  - held-out   1 reps — data_btc_10s:ccd1488a-217e-4d80-b5db-3a92e4c2b1ab.mp4
  - held-out   1 reps — data_btc_10s:d0d7ea77-7059-43da-8978-54f62609ddea.mp4
  - train      3 reps — data_crawl_10s:db630241-de1e-4c09-9f0d-e4be4868fb26.mp4
  - train      1 reps — data_btc_10s:db9be245-1903-4c86-b9e8-092dfd46e836.mp4
  - train      1 reps — data_btc_10s:dbc6d790-ce92-490a-b6d2-fcd5091f4e49.mp4
  - train      1 reps — data_btc_10s:ddd0e0e3-87c2-4673-a19c-04dd36650bc0.mp4
  - held-out   1 reps — data_btc_10s:e2194f47-d711-4867-a6c5-b86776cd4584.mp4
  - train      2 reps — data_crawl_10s:ecbdf039-311d-4a51-aee8-3ab4b0c78f4e.mp4
  - train      3 reps — data_btc_10s:ed9197fd-a379-4ab0-851f-58cc16018309.mp4
  - train      1 reps — data_crawl_10s:efa22820-5815-44f2-930e-cbbfac44616d.mp4
  - train      3 reps — data_crawl_10s:f0c459f8-219e-4e58-8ea3-84556657f964.mp4
  - train      1 reps — data_crawl_10s:f20150e2-f6e1-41e9-ab13-9d1e42599bba.mp4
  - held-out   4 reps — data_crawl_10s:f32c33d2-e298-499a-a61e-7236d6f1ba64.mp4
  - train      1 reps — data_btc_10s:f57677a3-53da-45c5-b822-4889815d73bc.mp4
  - train      1 reps — data_crawl_10s:f9d9d0bb-7286-4074-8d3c-e73d4072ad79.mp4
  - train      1 reps — data_btc_10s:fb41f86f-4a12-41b6-9604-635b0673c845.mp4
  - train      1 reps — data_crawl_10s:fb61ece9-f336-4820-b7e7-b54b245408a0.mp4
  - train      1 reps — data_btc_10s:fea6204d-584b-4f99-aa64-8b5347d8fdc3.mp4
  - train      1 reps — data_btc_10s:feb00740-45a3-4cb6-ba69-38c84c3fe017.mp4
  - train      1 reps — data_btc_10s:fefc8c6d-2552-46fe-a603-01fa9d7067d3.mp4
  - train      1 reps — data_crawl_10s:ff6ee011-4333-4ccc-84a1-f9387a3c7e21.mp4

fault: 6 videos / 16 reps

  - fault        3 reps — incorrect:Barbell Biceps Curl 2.mp4
  - fault        1 reps — incorrect:Barbell Biceps Curl 3.mp4
  - fault        4 reps — incorrect:Barbell Biceps Curl 5.mp4
  - fault        4 reps — incorrect:Barbell Biceps Curl 6.MOV
  - fault        1 reps — incorrect:BarbellCurl.mp4
  - fault        3 reps — incorrect:Barbells Bicep curl 4.mp4

control: 1 videos / 1 reps

  - control      1 reps — incorrect:Barbell Biceps Curl 1.mp4

## bench_press

Good: 55 videos / 95 reps

  - held-out   1 reps — data_btc_10s:00fc7fe1-cabf-4739-a6d7-f39d78252747.mp4
  - held-out   2 reps — data_crawl_10s:058f87df-a9d6-4ef4-af3c-7533918da4db.mp4
  - held-out   5 reps — data_crawl_10s:0962f932-131d-4e9c-974d-7a1724a7b653.mp4
  - train      1 reps — data_crawl_10s:10c4e64c-5089-46c1-8973-d9abaeb4efc3.mp4
  - train      1 reps — data_btc_10s:11afa767-843e-45a8-ae0b-cbb1d6c1c2a8.mp4
  - train      1 reps — data_crawl_10s:15a4da6d-4582-42f0-ada4-5bd6d4e34cdb.mp4
  - train      5 reps — data_btc_10s:1d932739-b631-4c60-ae9e-ea04edd84464.mp4
  - train      1 reps — data_btc_10s:1f1fa66f-9dca-411e-949f-4b2a3f5d4b0a.mp4
  - held-out   2 reps — data_crawl_10s:21aa3606-2346-4686-8a03-36ae36b9fa32.mp4
  - train      1 reps — data_btc_10s:24f30d8f-221c-430d-82c6-c9ca19fa31e0.mp4
  - train      2 reps — data_crawl_10s:28deedd1-8428-4678-b44e-58e819af076c.mp4
  - train      1 reps — data_btc_10s:2a564eaf-f614-44c2-ad04-051f0366570e.mp4
  - held-out   1 reps — data_btc_10s:366f9c08-7514-40cb-b619-db716770c9e1.mp4
  - held-out   2 reps — data_crawl_10s:3c8aa7bf-ef64-43a7-8d1b-2b1ca0849c5c.mp4
  - held-out   1 reps — data_crawl_10s:3ef22167-eb82-4f4b-a3b7-9ca7cbfe3df4.mp4
  - train      1 reps — data_btc_10s:41196bb8-db85-4d6e-a234-341ba72a4ea2.mp4
  - train      1 reps — data_crawl_10s:42e663d4-56ca-4aa9-b84e-13322f4dda29.mp4
  - train      2 reps — data_crawl_10s:44ef6e59-2ac0-424e-bb69-645f7015a330.mp4
  - train      1 reps — data_btc_10s:59781328-d888-4882-a691-63ec62a5b44a.mp4
  - train      1 reps — data_btc_10s:5bc058a5-3ccb-4813-81b0-c9f19475e2b0.mp4
  - train      1 reps — data_crawl_10s:5c0c9921-10b5-4ce1-bed6-426dd32b4224.mp4
  - train      1 reps — data_btc_10s:60f33547-8a7e-4bf3-8c4e-adeacdeed789.mp4
  - train      2 reps — data_btc_10s:63e0b4c5-0c75-40b2-8d29-48e52cb854c1.mp4
  - train      1 reps — data_btc_10s:6ae92cde-70cc-4f20-ae0e-d7fd52d6f081.mp4
  - train      1 reps — data_crawl_10s:6af459fd-7738-4fb4-853c-e401f0db41be.mp4
  - train      1 reps — data_btc_10s:6c14d0f1-aa1d-47bc-95ab-2b2f34ef51c6.mp4
  - train      1 reps — data_btc_10s:7152344b-a1bf-47ea-bfb8-c5e3011aa00c.mp4
  - train      1 reps — data_btc_10s:7199d141-0557-4666-b5fb-6195684cf33e.mp4
  - train      1 reps — data_btc_10s:800a0df8-b631-442a-8add-575fa6dad10e.mp4
  - train      1 reps — data_crawl_10s:80c36bba-7da6-4549-b54f-4210f598db82.mp4
  - train      2 reps — data_btc_10s:83395be3-f07e-42d5-8cf9-7d50772ad9c7.mp4
  - train      1 reps — data_btc_10s:83f1eb1b-8185-4e56-8c5e-4998db413c00.mp4
  - train      3 reps — data_btc_10s:8a178581-c265-4859-a711-89d3be4cb079.mp4
  - held-out   2 reps — data_btc_10s:8ea0a7b2-42bb-4012-b8a7-1b4eb2eb3f75.mp4
  - train      1 reps — data_crawl_10s:8faef8cf-8065-435a-be16-f419631860f3.mp4
  - train      4 reps — data_crawl_10s:967f05bd-a51e-4968-8db5-0a315b7e191d.mp4
  - held-out   3 reps — data_crawl_10s:96fd97f4-6969-4d47-bb48-0a78acddf973.mp4
  - train      2 reps — data_btc_10s:9737fc1d-5169-41d8-a547-ab609bde2453.mp4
  - train      3 reps — data_btc_10s:97bb018f-572b-42fa-9777-52969dccb020.mp4
  - train      1 reps — data_btc_10s:a1876b71-03a5-456b-a382-2a9f17ec6bed.mp4
  - train      1 reps — data_btc_10s:a264a16f-749c-4463-ac6e-2b1d69333188.mp4
  - train      1 reps — data_btc_10s:a33dfc53-f7fd-4ab0-a57d-ddb25d24f3e8.mp4
  - train      2 reps — data_btc_10s:a442b7f8-ddf6-458a-bf3c-fbfe457b956d.mp4
  - held-out   2 reps — data_crawl_10s:ad47dcf8-9b5e-4d94-8e33-801f240a5d9a.mp4
  - train      2 reps — data_btc_10s:b2892672-7b27-4da9-b2ca-5d979fb5d5a9.mp4
  - train      3 reps — data_crawl_10s:b6faa854-d453-4684-8403-586d820e6149.mp4
  - train      1 reps — data_btc_10s:ba930096-ff8e-4b76-ab42-54c9b422eb0d.mp4
  - train      3 reps — data_crawl_10s:bd774c21-3663-48fd-970e-4d4cd9f47eeb.mp4
  - train      3 reps — data_crawl_10s:c330c5b8-5805-4dcc-9dc1-9e0780252817.mp4
  - train      2 reps — data_btc_10s:d198b21a-cd19-4186-ac45-5c254508b03b.mp4
  - train      4 reps — data_crawl_10s:d4fd1de2-c3c1-4379-9757-636967f37ed4.mp4
  - train      1 reps — data_crawl_10s:d702b4f0-1e86-45a6-8329-79b304c39a83.mp4
  - train      2 reps — data_btc_10s:d9bd416e-04cc-44b2-916c-ba7a08b780ad.mp4
  - held-out   1 reps — data_btc_10s:e39313a5-6edd-4f1c-9716-f86f3e07ff20.mp4
  - train      1 reps — data_btc_10s:f48bb23c-ded7-4cff-ac59-86197fae8a36.mp4

control: 3 videos / 11 reps

  - control      6 reps — incorrect:Bench Press.mp4
  - control      3 reps — incorrect:Bench press 2.mp4
  - control      2 reps — incorrect:BenchPress.mp4

## deadlift

Good: 31 videos / 61 reps

  - train      1 reps — data_crawl_10s:0925f4eb-58fa-4e45-a6e7-e03265f0372d.mp4
  - held-out   1 reps — data_crawl_10s:096dc686-5b40-4e09-998d-ea556004b722.mp4
  - held-out   1 reps — data_crawl_10s:1ac971de-e625-4c80-9248-fed992df8105.mp4
  - train      1 reps — data_btc_10s:224b0450-d38c-4dfa-9adb-5699aca9110b.mp4
  - held-out   1 reps — data_crawl_10s:27cf6847-84de-4e59-bafa-f1b22d449ad5.mp4
  - train      2 reps — data_crawl_10s:27d43f0b-0e8f-45e6-80e5-e65a2b1c7b50.mp4
  - train      1 reps — data_crawl_10s:2e22d77e-94ce-47f6-912d-a28f1c4f70cf.mp4
  - train      2 reps — data_crawl_10s:516273ac-d834-4336-b735-0f3009eef3cc.mp4
  - held-out   1 reps — data_crawl_10s:5d221d49-d691-4581-a76e-d139e80df0d9.mp4
  - train      2 reps — data_crawl_10s:5f16d9eb-3d0a-4f1d-97d7-0e9b05393829.mp4
  - train      3 reps — data_crawl_10s:5f520743-d93f-4b0f-9ed0-d7eab1a7f739.mp4
  - train      3 reps — data_crawl_10s:625d3ad8-6ac0-42a9-acb0-dc84fd260424.mp4
  - train      1 reps — data_crawl_10s:6462b813-527f-407d-b636-93dd10a8b948.mp4
  - held-out   4 reps — data_crawl_10s:6c0028f5-d3b1-4075-a2d5-d176b3e7dafb.mp4
  - train      4 reps — data_crawl_10s:79dee13d-13ab-460e-997b-7283ef9c242b.mp4
  - train      2 reps — data_crawl_10s:7c55df16-fa5d-4080-bdd5-310a66d72a2d.mp4
  - train      3 reps — data_crawl_10s:7f1654d5-8fee-4c31-b67c-c25aeb95cdd5.mp4
  - train      1 reps — data_crawl_10s:812f89ff-1130-4439-aac6-62fd8c519593.mp4
  - train      4 reps — data_crawl_10s:8a7a0a83-339f-485c-9063-c4175e0349f7.mp4
  - train      3 reps — data_crawl_10s:8f36733f-e692-49d7-8bfa-237467959303.mp4
  - train      1 reps — data_crawl_10s:9262eaae-fe13-4d51-af06-be2c70da0503.mp4
  - train      4 reps — data_crawl_10s:995f7850-58e2-4c7a-8c3a-165d874f12ec.mp4
  - train      2 reps — data_btc_10s:aaa80aa2-6035-4c33-b877-b39364da0aaf.mp4
  - train      1 reps — data_crawl_10s:b6fbc8b7-e2be-4898-8be4-60e4bcfc5533.mp4
  - train      2 reps — data_btc_10s:c221c2ef-a523-4c0c-acb8-77e1e0c40c19.mp4
  - train      1 reps — data_crawl_10s:cc018374-fcf7-47aa-8bdb-3f7bccf4f4cc.mp4
  - train      2 reps — data_crawl_10s:d8567dbc-38cc-4cb2-bc79-ca64239c4b52.mp4
  - train      2 reps — data_crawl_10s:e6fa6400-593b-4f65-adc7-04b88e005d2c.mp4
  - held-out   1 reps — data_btc_10s:e950794c-c95e-4462-8643-edba41afbd3f.mp4
  - train      1 reps — data_btc_10s:edbc55d6-3cde-4ee6-983f-95927ccfa6f6.mp4
  - train      3 reps — data_crawl_10s:fad0c258-c9e9-419a-a813-29e86ee6886d.mp4

fault: 1 videos / 1 reps

  - fault        1 reps — incorrect:Deadlift_.mp4

control: 2 videos / 4 reps

  - control      3 reps — incorrect:Deadlift 32.mp4
  - control      1 reps — incorrect:Deadlift 4.mp4

unlabeled: 2 videos / 5 reps

  - unlabeled    3 reps — incorrect:Deadlift 1.mp4
  - unlabeled    2 reps — incorrect:Deadlift 2.MOV

## hammer_curl

Good: 58 videos / 137 reps

  - held-out   1 reps — data_crawl_10s:025f35e2-102a-4f99-bca8-16cd509774f3.mp4
  - held-out   3 reps — data_crawl_10s:05b6578e-f240-4953-b597-dd85b537eee5.mp4
  - held-out   5 reps — data_btc_10s:11405bb0-a4a5-4ada-bcf6-8642e0450862.mp4
  - train      2 reps — data_btc_10s:1dd57764-9e8c-492e-9fce-8c790e30421b.mp4
  - train      3 reps — data_crawl_10s:274d3a10-a171-49b9-8a0d-ff38054e5e48.mp4
  - train      6 reps — data_btc_10s:2a5ec829-4120-4658-a29d-ee2d223b735b.mp4
  - train      1 reps — data_crawl_10s:2d518a65-4a3a-4db6-b8b8-e914096c9831.mp4
  - train      3 reps — data_crawl_10s:355a8c82-a19d-4739-b9f5-a4d22aca8e98.mp4
  - held-out   1 reps — data_crawl_10s:370bff27-41c5-4bdc-b160-2a74c1ab742c.mp4
  - train      2 reps — data_crawl_10s:386c14ce-4800-4462-bd0d-669a38a2d85c.mp4
  - train      2 reps — data_crawl_10s:388ccfd0-cd61-4baf-bf0b-1ba409f5a923.mp4
  - train      2 reps — data_crawl_10s:3b4df2b0-a5d7-4d8b-b349-a6afac2ccda9.mp4
  - held-out   3 reps — data_btc_10s:3d7cfe0f-0799-4736-82ce-a4d4068e7c32.mp4
  - held-out   1 reps — data_crawl_10s:3fef36a1-c2ea-40bf-8204-e35aa3825d1d.mp4
  - held-out   3 reps — data_btc_10s:46326f15-0403-4b64-8b34-cd57bb099ff6.mp4
  - train      3 reps — data_btc_10s:49fed279-c058-48bd-929b-b8bb0f474ba8.mp4
  - train      1 reps — data_crawl_10s:5a7a593c-ee6a-4e2d-be88-44602a692592.mp4
  - train      3 reps — data_crawl_10s:5caf4fbb-8206-45b4-b059-a5ba94a81b6e.mp4
  - train      3 reps — data_btc_10s:63e0936f-5022-4ec2-8094-f4a85b819820.mp4
  - train      4 reps — data_btc_10s:6547c025-cc65-429b-924f-086ae0c845c6.mp4
  - train      2 reps — data_crawl_10s:72400ace-bc65-4e16-978d-ffd01995debf.mp4
  - train      2 reps — data_crawl_10s:74ec856b-7a54-47b9-8944-646ee276dcad.mp4
  - train      3 reps — data_crawl_10s:796e272f-a8e1-4e30-806e-ab02ace4456e.mp4
  - train      1 reps — data_btc_10s:79a0587d-5215-40ff-b075-4a6bed244e21.mp4
  - train      2 reps — data_crawl_10s:79fe7746-c205-411d-bc02-14764cc1a065.mp4
  - train      3 reps — data_crawl_10s:7ac6ad78-bb78-45e4-a2c0-38e22ae6dbc9.mp4
  - train      2 reps — data_crawl_10s:7b16d137-3cb3-4a8a-a7af-429f46aaaec5.mp4
  - train      4 reps — data_btc_10s:7c64b9de-3c8a-45b4-88cc-1b2732e5550b.mp4
  - train      1 reps — data_crawl_10s:82352475-2dc4-403f-a360-4767c1a3ef84.mp4
  - train      2 reps — data_crawl_10s:8664b054-7588-470f-ba30-54229f7fd97d.mp4
  - train      1 reps — data_crawl_10s:8aa77964-8055-4c92-b4c7-e256dc8873df.mp4
  - train      1 reps — data_btc_10s:8b03b2ca-0473-4224-b96f-d1c91543e4ee.mp4
  - train      5 reps — data_crawl_10s:981db855-d65a-4a27-8e46-fb0bccbeab29.mp4
  - held-out   3 reps — data_crawl_10s:98f7d897-7b6d-40ae-a866-c25feaf68768.mp4
  - train      1 reps — data_btc_10s:9932a977-7ce8-43b6-8465-55910e585f50.mp4
  - train      2 reps — data_crawl_10s:9a12072d-3412-445d-9d2b-0fd22773e166.mp4
  - held-out   2 reps — data_crawl_10s:9d3b3deb-0b27-441e-97c8-bac537d28d16.mp4
  - train      2 reps — data_btc_10s:a13d8f9c-803a-42b3-af38-7afab4c668c9.mp4
  - train      2 reps — data_crawl_10s:ad3e30e5-ca2d-4275-9678-1804612011dc.mp4
  - train      1 reps — data_crawl_10s:b01049e8-a2c3-479c-973a-049c2a743cb0.mp4
  - train      3 reps — data_crawl_10s:b481cd3d-99c0-4eec-9f41-1468c3dfa32e.mp4
  - train      2 reps — data_crawl_10s:b628aaa9-b2c3-4b8a-9aaf-2c3d536ec348.mp4
  - train      1 reps — data_btc_10s:bbf51c79-5935-4d47-b35c-c853f9148d14.mp4
  - held-out   2 reps — data_crawl_10s:c46034b9-5996-4a8f-8187-28466a3cd42a.mp4
  - train      3 reps — data_btc_10s:c53d7fbc-32e4-4768-9068-127206bfa2da.mp4
  - held-out   2 reps — data_btc_10s:cde574c7-b53f-4eb9-b831-3296640dc9bc.mp4
  - train      2 reps — data_crawl_10s:ce7652ea-b009-45b4-a806-44091ec282b5.mp4
  - train      2 reps — data_btc_10s:d02465a2-b7e5-4783-856a-2d7938bb4b5b.mp4
  - train      1 reps — data_crawl_10s:d749d6f2-6deb-4594-89ba-4ff0d8979f07.mp4
  - train      3 reps — data_crawl_10s:e5936ad9-cdb1-4c9a-8aec-fc3c0fe2c763.mp4
  - train      4 reps — data_crawl_10s:e9fee8fb-142d-49b5-b522-70942ae936fb.mp4
  - train      3 reps — data_crawl_10s:ee30a3fe-3ad3-4933-9fb8-e2a701156c3e.mp4
  - train      2 reps — data_crawl_10s:ef8271b7-6bc8-412c-bf1f-f2b0ad8b0161.mp4
  - train      3 reps — data_btc_10s:efe77b9d-6bea-43ab-b5bd-43097f39f440.mp4
  - train      1 reps — data_crawl_10s:f03dd5c0-7709-4c34-8754-883c0c10e609.mp4
  - train      3 reps — data_crawl_10s:f1dca34f-2866-4d72-a6f1-3a546fc7b136.mp4
  - held-out   4 reps — data_crawl_10s:f4c0e974-7662-4de6-96b2-769fb5773c79.mp4
  - train      2 reps — data_btc_10s:fd531422-9371-456e-88ba-b91ee6bd26bf.mp4

fault: 2 videos / 3 reps

  - fault        2 reps — incorrect:Hammer curl2_.mp4
  - fault        1 reps — incorrect:HammerCurl.mp4

control: 1 videos / 3 reps

  - control      3 reps — incorrect:Hammer Curl.mp4

unlabeled: 1 videos / 7 reps

  - unlabeled    7 reps — incorrect:Hammer Curl 3.MOV

## lat_pulldown

Good: 48 videos / 75 reps

  - held-out   1 reps — data_btc_10s:031ea99d-e6e0-46d2-ad1f-e12de8ed568d.mp4
  - held-out   1 reps — data_btc_10s:041c91c1-62e1-4c45-b2fa-f67fde201a18.mp4
  - held-out   3 reps — data_btc_10s:0430df51-c798-4c19-ab8d-93944d9f1c86.mp4
  - train      4 reps — data_crawl_10s:099787fc-f4d1-4e60-a421-762323db20b4.mp4
  - train      1 reps — data_btc_10s:0b9d0bcb-a69f-4b0f-a1d2-73116a4498da.mp4
  - train      2 reps — data_crawl_10s:1b55919d-3b18-4cf3-8571-c3e47c42788f.mp4
  - train      1 reps — data_btc_10s:1b9c64af-54b6-4703-9d47-4585f105aa4c.mp4
  - train      1 reps — data_btc_10s:1c6a9d75-2f6b-41ba-809e-1fdae0daf08f.mp4
  - held-out   2 reps — data_crawl_10s:1ef62f69-9313-4cbf-b829-ff8d24947a46.mp4
  - train      2 reps — data_crawl_10s:1f37b1d3-ed04-42c0-821a-e05aefede650.mp4
  - train      1 reps — data_btc_10s:20b6f59e-b16a-4561-8601-e760143e6c86.mp4
  - train      1 reps — data_btc_10s:2469676c-3783-4e33-a2be-e658a4f20f5f.mp4
  - held-out   1 reps — data_btc_10s:2a2f46f4-5466-43bb-bfc1-fcdf1013ed31.mp4
  - held-out   2 reps — data_crawl_10s:35480102-1704-4abc-8fcf-4a06d0f4019d.mp4
  - held-out   1 reps — data_crawl_10s:3b7c3557-b2d5-40fb-899d-cb06006c1892.mp4
  - train      1 reps — data_btc_10s:41c7f9c0-ef3e-4204-a475-eb272abe726a.mp4
  - train      1 reps — data_btc_10s:4359bb50-58f5-48cf-8ed3-28b1566a2429.mp4
  - train      3 reps — data_crawl_10s:482a2e05-24a0-4ff1-9bbd-d72134ed6e38.mp4
  - train      2 reps — data_crawl_10s:4c82bbe0-0d64-48ab-9c92-e89351d5e848.mp4
  - train      1 reps — data_btc_10s:4f14f958-4f11-4d0c-943c-c5ce1d1d290a.mp4
  - train      3 reps — data_crawl_10s:4f6fe9c4-7b3d-481f-834f-d8b3ef5bf7bd.mp4
  - train      1 reps — data_btc_10s:563e590c-614b-4b40-99f5-3f6f8fa3571a.mp4
  - train      1 reps — data_btc_10s:60581049-ff8b-41e2-89c5-36dfb6bad64a.mp4
  - train      1 reps — data_btc_10s:62113f5e-1336-478f-958e-e7f3f84908a0.mp4
  - train      1 reps — data_btc_10s:64ed2a55-dd80-42ec-9434-2012476dfc78.mp4
  - train      1 reps — data_btc_10s:76c177dd-eb91-464f-97b0-0088dc01ddb9.mp4
  - train      1 reps — data_btc_10s:7b8e677e-b102-4e1e-870a-fa78983d24af.mp4
  - train      2 reps — data_btc_10s:87092e53-baca-4455-ad0a-abc65f66cf09.mp4
  - train      1 reps — data_btc_10s:910474d3-9306-4b55-a48c-3a362eb2e8ad.mp4
  - train      1 reps — data_btc_10s:9333f933-3976-4759-a11a-bd01d13d46c3.mp4
  - train      3 reps — data_btc_10s:9464b993-0c46-4c9b-99fd-a699fc1da899.mp4
  - train      2 reps — data_crawl_10s:98dfe954-7b5b-4258-994f-d81209a70d43.mp4
  - train      1 reps — data_btc_10s:a7a94aab-0ca7-42d7-b2f8-8297bd2e2848.mp4
  - held-out   2 reps — data_crawl_10s:b7012496-9d7e-4aeb-8770-038449e96a20.mp4
  - train      1 reps — data_btc_10s:b7fa3604-cf1d-4278-9b3f-eca659c6cac7.mp4
  - train      4 reps — data_crawl_10s:bbdad79d-a2a9-4833-851b-ea78e5dbc6d9.mp4
  - held-out   1 reps — data_btc_10s:c9a7a309-953e-421c-a04c-425af42e7185.mp4
  - train      1 reps — data_btc_10s:cacfe35f-ed39-4bc0-b8cb-fbb76a309d90.mp4
  - train      1 reps — data_btc_10s:d3b15a62-61f4-43c0-8fee-71447197c309.mp4
  - train      3 reps — data_crawl_10s:da4dfaf9-6e03-4ec3-9972-32b3b8bd8894.mp4
  - train      2 reps — data_crawl_10s:dea7bdc9-2048-434c-b192-29576e4a57ad.mp4
  - train      2 reps — data_crawl_10s:e1377afd-1560-4044-aaaf-c35441081f17.mp4
  - train      1 reps — data_btc_10s:e1776449-5a23-4274-b555-9615f1a4d680.mp4
  - train      2 reps — data_crawl_10s:e4c6b53b-25f2-40a8-844e-eef90e213e7d.mp4
  - train      1 reps — data_btc_10s:e7f6d402-aef3-4c74-ab59-d964d6c01f91.mp4
  - train      1 reps — data_btc_10s:e91d7b5c-12e4-4963-9133-d25858acd7fb.mp4
  - held-out   1 reps — data_crawl_10s:eb443c76-198f-4d29-8ed4-fba92aa565b0.mp4
  - train      1 reps — data_btc_10s:f676fff7-69e9-4b3d-9127-0664c15afb91.mp4

fault: 3 videos / 15 reps

  - fault        3 reps — incorrect:Lat pulldown 1.mp4
  - fault        2 reps — incorrect:Lat pulldown 5.mp4
  - fault       10 reps — incorrect:Lat Pulldown 6.MOV

control: 3 videos / 7 reps

  - control      1 reps — incorrect:Lat Pulldown 2.mp4
  - control      3 reps — incorrect:Lat Pulldown 3.mp4
  - control      3 reps — incorrect:Lat Pulldown 4.mp4

## pull_up

Good: 49 videos / 186 reps

  - held-out   3 reps — data_btc_10s:02cfadb3-9ef9-42dc-8234-e149887540a1.mp4
  - held-out   3 reps — data_btc_10s:04a2fdf5-1bc5-4947-b3b8-a983f6778bc9.mp4
  - held-out   3 reps — data_btc_10s:0689e8e0-7ce6-4c38-b38c-673997295c7a.mp4
  - train      4 reps — data_btc_10s:16f29b6d-ed0c-46e5-80e0-8a83fc97d4de.mp4
  - train      6 reps — data_crawl_10s:1d2780ca-408a-4103-a318-f12af39899ad.mp4
  - train      1 reps — data_btc_10s:1e9f9e12-99d5-4bbf-a3cb-d6379e44203f.mp4
  - train      1 reps — data_btc_10s:22d3f939-959a-42e9-bc1b-348d8075bf5d.mp4
  - train      6 reps — data_crawl_10s:24d8b0df-c6b2-489b-89eb-2bbf633c77d3.mp4
  - held-out   1 reps — data_crawl_10s:26356bcb-6ada-4d7f-b395-b685d79afbfc.mp4
  - train      4 reps — data_btc_10s:287f4a31-a40a-4d3e-8732-8f2c2f0dc4ee.mp4
  - train      4 reps — data_crawl_10s:2be38953-6a2b-4e62-8fde-44e6b4bc49cd.mp4
  - train      2 reps — data_btc_10s:2ca73f8a-d5d6-44b2-94bc-471000d2ae16.mp4
  - held-out   1 reps — data_btc_10s:3221beac-5143-4d24-9ee1-2680d82dc8d7.mp4
  - held-out   6 reps — data_crawl_10s:329615cb-e084-4ec0-8b1d-478057fd089f.mp4
  - held-out   3 reps — data_btc_10s:41c17e19-38c0-402e-872f-1688113f7b4b.mp4
  - train      5 reps — data_crawl_10s:455718ef-fd84-430d-b979-e8ea04026096.mp4
  - train      3 reps — data_crawl_10s:47a6cd80-bd24-402d-9847-60eeab6a47b6.mp4
  - train      6 reps — data_crawl_10s:5adbab5e-e485-491f-bf6d-50d6d8ac7cfe.mp4
  - train      5 reps — data_crawl_10s:750d7f07-0a1e-4d6f-b2f3-50d478103dec.mp4
  - train      1 reps — data_crawl_10s:787d4fea-60cf-45c3-a883-1a24232c7cb6.mp4
  - train      4 reps — data_btc_10s:7c13f533-cfab-4322-bb6f-e74a9ac81049.mp4
  - train      5 reps — data_btc_10s:7ca2ddfb-bd69-42a6-ac83-18e11aaf8242.mp4
  - train      2 reps — data_btc_10s:7f4bdcd1-a26c-4217-b9a1-a657758bc329.mp4
  - train      4 reps — data_btc_10s:829e790f-d36c-4f7c-9edf-5e4457f1fead.mp4
  - train      4 reps — data_crawl_10s:8cd92461-4c73-4693-95ae-101dddf8751c.mp4
  - train      5 reps — data_btc_10s:9880b77b-a7b5-48d5-8b68-3d03c68bd2fb.mp4
  - train      1 reps — data_btc_10s:9a932421-c3fc-4c61-906f-8d6eec4f68e8.mp4
  - train      5 reps — data_crawl_10s:9dd66562-a708-4553-b684-996de1425ddf.mp4
  - train      6 reps — data_crawl_10s:9e25f5ea-7fd6-4eaa-a208-5317efb5ab59.mp4
  - train      7 reps — data_crawl_10s:a01fbc49-cbf4-4af1-ba42-2020d02bd890.mp4
  - train      6 reps — data_crawl_10s:ab5e1c37-879c-4a9e-b848-d741a118afb7.mp4
  - train      5 reps — data_crawl_10s:abd39f01-b130-4290-93b8-673ff405ff29.mp4
  - train      4 reps — data_crawl_10s:b2d33bbf-054d-4e62-ac2e-9fcacf396aa0.mp4
  - held-out   2 reps — data_btc_10s:b85d5ade-55e1-47e7-90b2-41c64b5477e5.mp4
  - train      8 reps — data_crawl_10s:bba620bb-7ebf-4075-a025-47d9d5246615.mp4
  - train      4 reps — data_btc_10s:c58e2bdd-e27d-4026-9f07-28ecbab650e3.mp4
  - held-out   4 reps — data_crawl_10s:c6b4503f-ca8a-40cd-9d81-85a5f846cc76.mp4
  - train      1 reps — data_btc_10s:d05a8e7b-abd2-4936-a655-05d6be3e2f67.mp4
  - train      4 reps — data_crawl_10s:d1717001-40df-4bd2-9979-5cefc86e673c.mp4
  - train      3 reps — data_btc_10s:da71f302-5aab-4848-a75b-6c17568341d3.mp4
  - train      3 reps — data_crawl_10s:dcead1aa-1d9b-47c0-ac20-c776dec48197.mp4
  - train      3 reps — data_crawl_10s:dde979e6-602e-41d5-a4d8-f17455def825.mp4
  - train      2 reps — data_crawl_10s:ea8a172e-f259-4525-8c6a-b3d811734194.mp4
  - train      4 reps — data_btc_10s:f2bd074e-5afe-4e46-95b7-b697d3965275.mp4
  - train      5 reps — data_crawl_10s:f2ed5d24-ee9a-414b-9742-3781dc2ef713.mp4
  - train      6 reps — data_crawl_10s:f408b328-7606-4cd4-abda-fcb4692abf93.mp4
  - train      4 reps — data_btc_10s:f57a7dde-51f8-4e2e-91a3-94ac4462bd3a.mp4
  - held-out   4 reps — data_crawl_10s:fce8f774-b869-4202-9a55-a16afea8cc1d.mp4
  - train      3 reps — data_crawl_10s:ffc41a52-7154-4c1e-b9e1-139629fff91a.mp4

fault: 1 videos / 1 reps

  - fault        1 reps — incorrect:Push up 4.mp4

control: 3 videos / 13 reps

  - control      1 reps — incorrect:Pull up.mp4
  - control      5 reps — incorrect:Pull up 2.mp4
  - control      7 reps — incorrect:Pull up 3.MOV

## push_up

Good: 57 videos / 266 reps

  - train      4 reps — data_crawl_10s:01b09356-3985-474f-827f-20c79cfcda78.mp4
  - held-out   5 reps — data_crawl_10s:02dd7b9d-c7fe-41b8-993a-e250b07a5ceb.mp4
  - held-out   6 reps — data_btc_10s:03dc159f-52c7-423d-8515-ced72e1ea74a.mp4
  - train      2 reps — data_btc_10s:04b354fe-de93-4950-addf-f12c3436da63.mp4
  - train      2 reps — data_btc_10s:1027d61d-45ed-4a3e-88cb-e02046d4a050.mp4
  - train      4 reps — data_btc_10s:103a8f70-11b1-4790-bedc-5db74aa61153.mp4
  - train     12 reps — data_crawl_10s:10cad66c-a298-4de5-ac55-16ff825f8101.mp4
  - train      2 reps — data_btc_10s:121c5c7c-aeb5-4a50-a222-c5bbb1242890.mp4
  - held-out   3 reps — data_btc_10s:1629286c-2006-4033-b467-82c8f583e80e.mp4
  - train      6 reps — data_btc_10s:1826a515-5f2a-4a0c-80bc-6721e64a5e84.mp4
  - train      1 reps — data_btc_10s:267bfdf2-42a2-4127-b9e1-683b58128a8a.mp4
  - train      4 reps — data_btc_10s:275216cf-788c-4ab3-a219-462cc7734296.mp4
  - held-out   1 reps — data_btc_10s:2a36e094-8d96-4b02-bc21-136aabba3c39.mp4
  - held-out   5 reps — data_crawl_10s:2a54167d-a281-4825-8de2-826ae6a8c608.mp4
  - held-out   3 reps — data_btc_10s:2d17219e-a564-4cf5-a788-565b1a08a66e.mp4
  - train      1 reps — data_btc_10s:34456f4a-74f5-4a73-8556-8e25f7a56849.mp4
  - train      2 reps — data_btc_10s:42998ce3-de23-4757-a65f-4544fe66c7ba.mp4
  - train      3 reps — data_btc_10s:44bb833e-d80e-4f7b-b804-ad297a0d5dc7.mp4
  - train      2 reps — data_btc_10s:494e1c96-e20e-46ea-865a-e2134fe3718b.mp4
  - train      2 reps — data_btc_10s:4f9ac0bd-1f7a-41c7-83cc-8903a1ca1445.mp4
  - train      2 reps — data_btc_10s:50a78028-7b99-40b6-8080-29ea8756a58a.mp4
  - train      9 reps — data_crawl_10s:53f39e2a-4ca3-45d1-af84-6ddfde7ff818.mp4
  - train     10 reps — data_crawl_10s:57f76c55-838a-4184-9ad0-effced296b5c.mp4
  - train     12 reps — data_crawl_10s:5988dbc6-54e3-44fd-8657-e6ecfe674a63.mp4
  - train      5 reps — data_crawl_10s:5b596f14-2afd-45c1-a79b-f5b61bf050a7.mp4
  - train      9 reps — data_crawl_10s:5e507b14-eaeb-4b1a-9ff0-3de5883d0d22.mp4
  - train     11 reps — data_crawl_10s:63042b50-d561-4c73-98d2-266cd2703d94.mp4
  - train     12 reps — data_crawl_10s:64f7ef6d-5a82-48e1-b75f-cca64f151315.mp4
  - train      1 reps — data_btc_10s:6b5cf904-cf20-4639-bcef-d4a69399bdee.mp4
  - train      7 reps — data_crawl_10s:6e4f0e04-4dbd-476c-9884-a476bd7a2c33.mp4
  - train      5 reps — data_btc_10s:72ff63d4-cc00-43d2-9219-97ec76cadfb0.mp4
  - train      3 reps — data_btc_10s:750fe302-39be-4df5-9069-cbe19778c278.mp4
  - train      1 reps — data_btc_10s:9031afd6-154f-4b2c-82aa-5f6333065f36.mp4
  - held-out  12 reps — data_crawl_10s:929ecf92-a01b-4bb3-85b3-565891885bce.mp4
  - train      1 reps — data_btc_10s:936e84bd-e93d-42d6-8c22-a0499e0cf959.mp4
  - train      1 reps — data_btc_10s:98bc87d5-aba8-4a61-b887-6e7af8b38e5d.mp4
  - held-out   2 reps — data_btc_10s:9f9e2538-3096-4447-a8b8-2ebad046f578.mp4
  - train      8 reps — data_crawl_10s:a31bfef9-b3ea-4fb9-8541-572fa62f15bb.mp4
  - train      3 reps — data_crawl_10s:a7ea6f21-cafb-42e9-b682-501ac898a94a.mp4
  - train      1 reps — data_btc_10s:af1ee5e6-7e0b-4806-be91-d8a8f324ead4.mp4
  - train      2 reps — data_btc_10s:afbc948a-bd40-498c-a6a4-ea9548a2aca2.mp4
  - train      2 reps — data_btc_10s:b0369dea-601c-4c11-a7bb-dc2f54f3bf4e.mp4
  - train      8 reps — data_crawl_10s:bd26f1c8-271f-45d2-a877-0deaa4f6e6f2.mp4
  - held-out   2 reps — data_btc_10s:bea2dd1f-8229-446e-a08d-b43b58d42f14.mp4
  - train      4 reps — data_btc_10s:c31d5964-bfc6-4000-896c-e896d83d351d.mp4
  - held-out   7 reps — data_crawl_10s:c49d287e-b67b-4d5b-b04e-7bf1eb41d538.mp4
  - train     13 reps — data_crawl_10s:cd0c8018-d81a-4e53-862b-a7c7d6dbe254.mp4
  - train     14 reps — data_crawl_10s:d12f42f4-75d6-4d8d-8bf3-3032abd44cf5.mp4
  - train      1 reps — data_btc_10s:d7572bc8-8f66-41b7-90d4-445687d047f2.mp4
  - train      6 reps — data_crawl_10s:ddbcb5c7-c486-4e83-9897-4479cce20c85.mp4
  - train      1 reps — data_crawl_10s:df263b8f-5484-455d-a7e0-693c4bea229e.mp4
  - train      3 reps — data_btc_10s:ea6eadd2-3157-431c-a5a1-2a61ca41b751.mp4
  - train      1 reps — data_btc_10s:eba10589-6da6-4a6a-adec-cfaa92807daf.mp4
  - train      1 reps — data_btc_10s:f115b47a-cb8a-40d1-897e-689210f33d88.mp4
  - train      1 reps — data_btc_10s:f4375ddd-ac17-4c92-913f-74f4b7309f98.mp4
  - held-out   8 reps — data_crawl_10s:f5644403-f2b8-4594-b2c6-6649815f9de2.mp4
  - train      7 reps — data_crawl_10s:f61ae2a7-8b45-47eb-ad0a-305cf06853a0.mp4

fault: 2 videos / 4 reps

  - fault        2 reps — incorrect:Push up.mp4
  - fault        2 reps — incorrect:Push up 4.mp4

control: 1 videos / 1 reps

  - control      1 reps — incorrect:Pushup.mp4

## shoulder_press

> Reduced feature set: trunk-lean and shoulder-swing columns excluded because Stage 2 could not record them for part of this pool.

Good: 36 videos / 105 reps

  - train      1 reps — data_btc_10s:0773d026-012a-473e-b67e-9c1c1008e856.mp4
  - held-out   3 reps — data_crawl_10s:17496a37-c1f7-4105-9c07-e7cfbca06106.mp4
  - held-out   5 reps — data_crawl_10s:237de26b-2b1e-4f62-9844-b30fc9860c72.mp4
  - train      4 reps — data_btc_10s:23b87a25-ffff-456f-9273-1d01c07436ff.mp4
  - train      6 reps — data_crawl_10s:2b33c32e-9b15-46a3-9883-a8d83fe843e1.mp4
  - train      3 reps — data_btc_10s:2d25087d-8359-4d44-b3ba-5a8729b4c6e6.mp4
  - train      2 reps — data_btc_10s:2d66a1f0-5ecd-4b10-915a-cfa2ce4f6253.mp4
  - train      3 reps — data_crawl_10s:30fe126e-0985-48af-813f-65c30d49913d.mp4
  - held-out   3 reps — data_btc_10s:33d5a4a8-472a-4e9f-8b45-5b7d13d22be5.mp4
  - train      1 reps — data_btc_10s:4a85f009-fabf-47a8-9a71-abf597de69fb.mp4
  - train      4 reps — data_crawl_10s:51f72e68-ec28-4272-b15c-45586c244398.mp4
  - held-out   3 reps — data_crawl_10s:555859e7-8a16-4494-8dca-dff27cbdd9c8.mp4
  - train      4 reps — data_btc_10s:631bb12c-fe84-48ba-be8d-fa761de919df.mp4
  - held-out   1 reps — data_crawl_10s:6397dc79-5ba3-4244-a426-c24d6e7cfeb0.mp4
  - held-out   2 reps — data_crawl_10s:65c06385-fbf1-4245-bbda-3383e30f9df6.mp4
  - train      2 reps — data_btc_10s:6b084b5d-cb0b-4858-8f33-7be398bc5b7e.mp4
  - train      2 reps — data_btc_10s:8976df1d-1b92-46a3-bab2-48c37d5bef67.mp4
  - train      3 reps — data_btc_10s:8e84663f-54ac-4567-8908-cf8920bef95f.mp4
  - train      1 reps — data_crawl_10s:906237aa-2e24-48b5-9dda-49ad021a284c.mp4
  - train      1 reps — data_btc_10s:91fc6808-85e8-411c-a292-e7b0052782ee.mp4
  - train      1 reps — data_btc_10s:9fb592ae-b930-4e88-9a0b-1fe94f5a17ed.mp4
  - train      2 reps — data_crawl_10s:a34f39ab-161f-41fe-853d-3eeea21073bd.mp4
  - train      3 reps — data_crawl_10s:b066cbc1-931a-4af5-b668-36e98e7091b6.mp4
  - train      2 reps — data_crawl_10s:b8a72e6b-f7ad-406a-9aa5-a3df903ec40e.mp4
  - train      2 reps — data_btc_10s:be91c37b-7abd-437b-9049-763886f01461.mp4
  - train      5 reps — data_crawl_10s:cee97ae4-697f-4eba-9e48-e668f0568e3a.mp4
  - train      6 reps — data_crawl_10s:d03803cf-a5a4-4ae9-bc19-28bb9fcec3a5.mp4
  - train      4 reps — data_btc_10s:e2a9f922-9c51-459f-b5d5-c4f66a06e599.mp4
  - train      3 reps — data_btc_10s:e628301b-b3da-45e2-981e-4a8b3d2fc1ea.mp4
  - train      4 reps — data_btc_10s:eb384838-36ab-4ff5-b85c-cb1aeea35c6d.mp4
  - train      2 reps — data_btc_10s:edcd2838-41d6-4092-a2b6-4b00dcea82b2.mp4
  - train      4 reps — data_btc_10s:ef3d63b9-b1b2-48ab-9ac9-7d2d3fac3f91.mp4
  - train      4 reps — data_crawl_10s:f44ec93a-ce42-46a4-97f4-015bea952a00.mp4
  - train      3 reps — data_btc_10s:f49fee05-2c49-42c7-b28a-a87b2b1a279d.mp4
  - held-out   3 reps — data_btc_10s:fb02a6df-1836-47ff-bfd0-8e0e904607cb.mp4
  - train      3 reps — data_crawl_10s:fc319e88-4be0-467e-9dfd-cb7b3512f3ed.mp4

fault: 1 videos / 15 reps

  - fault       15 reps — incorrect:Shoulder press 2.MOV

control: 2 videos / 4 reps

  - control      2 reps — incorrect:Shoulder Press.mp4
  - control      2 reps — incorrect:ShoulderPress.mp4

## squat

Good: 72 videos / 171 reps

  - held-out   1 reps — data_crawl_10s:010470ae-997d-4dec-ac14-0eb862466491.mp4
  - train      1 reps — data_crawl_10s:06651774-141d-49f6-a5b5-314044c454b5.mp4
  - train      4 reps — data_crawl_10s:152cec7f-2e2f-484c-bdc2-a58e03e381ea.mp4
  - train      4 reps — data_btc_10s:199a6f9b-ae03-4317-9893-6e98e24d0f02.mp4
  - train      5 reps — data_crawl_10s:1e2c254b-0d5a-4fd6-a6d4-2681333d927b.mp4
  - train      1 reps — data_btc_10s:23b51474-f881-4edc-aeea-54b9101465d3.mp4
  - train      3 reps — data_crawl_10s:28ca66f7-5ced-4e60-8f47-50152302439e.mp4
  - train      3 reps — data_crawl_10s:29d8804e-dfc4-4961-ba6e-4168704c28b8.mp4
  - held-out   3 reps — data_crawl_10s:2a516b63-bccf-490e-807a-e6102303381f.mp4
  - train      3 reps — data_crawl_10s:2df1d9bc-0945-439f-a27c-8ab0d25b127c.mp4
  - train      3 reps — data_crawl_10s:313255a7-7c6a-4bba-acc3-8a0e3f74902b.mp4
  - train      1 reps — data_btc_10s:3633ed19-f655-4410-8ccc-5601c10855b8.mp4
  - held-out   1 reps — data_crawl_10s:38121baf-dd42-43e6-a5f4-15c9c3fd08b3.mp4
  - held-out   1 reps — data_crawl_10s:385c01f2-e604-46d4-a84b-949b733395dd.mp4
  - held-out   1 reps — data_btc_10s:3aba1cec-4663-4458-b924-81eb84e36c89.mp4
  - train      2 reps — data_btc_10s:43f0078a-3207-44a3-8bab-bcc2905c5d23.mp4
  - train      2 reps — data_crawl_10s:46018e2d-f905-4883-b72f-41082c0d4929.mp4
  - train      2 reps — data_btc_10s:4bed318c-1063-443d-a9a8-35133e5bdb71.mp4
  - train      4 reps — data_crawl_10s:4cd1af6b-3188-4402-b21b-9aba70e05c31.mp4
  - held-out   2 reps — data_crawl_10s:4cfcdaa2-8d11-452d-9921-0080857d954a.mp4
  - train      4 reps — data_crawl_10s:5010860f-ef14-49ee-baaa-222e310f34ab.mp4
  - train      3 reps — data_crawl_10s:51595044-8a41-46cb-9915-e2e970cc0570.mp4
  - train      2 reps — data_btc_10s:53f8129a-7280-46ce-be3f-d7812c7874a5.mp4
  - train      5 reps — data_crawl_10s:58fbf1d4-a165-43ba-a848-c7986373767e.mp4
  - train      3 reps — data_crawl_10s:5aa83733-033b-4e53-8332-17a2bfaee7f9.mp4
  - train      4 reps — data_crawl_10s:6dddd176-2460-48cf-bd01-3eaaa0dc754f.mp4
  - train      3 reps — data_crawl_10s:6eb155bd-81a2-4849-adfa-d4aa296392f5.mp4
  - train      2 reps — data_crawl_10s:70cb840f-2626-4c5e-b530-f1142de94195.mp4
  - train      2 reps — data_crawl_10s:71ef5d06-bfea-449b-8ff3-b428ae7dbaa7.mp4
  - train      3 reps — data_crawl_10s:7a483ceb-a276-4cf2-b09c-1895a0695190.mp4
  - train      3 reps — data_crawl_10s:7ddd38c8-0649-4092-8ddc-5ce2ba0bd4d1.mp4
  - train      4 reps — data_crawl_10s:823a1db4-de50-4f46-a009-d167a83ac71d.mp4
  - train      3 reps — data_btc_10s:86d985bd-9274-4d20-978b-6f8ab25c5005.mp4
  - train      3 reps — data_crawl_10s:88ebea7d-25ee-4471-8cd8-7695ed4d1ba6.mp4
  - train      2 reps — data_crawl_10s:897f5a21-f1a1-477e-aa8b-11b7ee9378d2.mp4
  - held-out   3 reps — data_btc_10s:898a4c8e-fb38-43cb-a163-889eb0739f05.mp4
  - held-out   2 reps — data_crawl_10s:8bd85f6b-1ab8-4b99-98fd-c5cde884674b.mp4
  - train      2 reps — data_crawl_10s:8e308f5b-a064-4277-902e-a217094e4f0a.mp4
  - train      1 reps — data_crawl_10s:8e51f84f-3a62-4ad2-a741-fac7608486ab.mp4
  - train      1 reps — data_crawl_10s:8f25a348-6597-443e-acc3-9326606654bb.mp4
  - train      2 reps — data_crawl_10s:905e1f72-d39c-4486-9620-7d6c559aec10.mp4
  - train      1 reps — data_btc_10s:980221e4-fec4-423b-b526-3476eb110eb5.mp4
  - train      4 reps — data_crawl_10s:9d3ca92d-9a3e-4902-a876-ea6982545eba.mp4
  - train      3 reps — data_crawl_10s:a04f386a-390f-481e-aacc-c899d8f2b102.mp4
  - train      2 reps — data_crawl_10s:a6adb0b9-898d-4f52-9ed1-39d480fa8db3.mp4
  - held-out   3 reps — data_btc_10s:a8334ce7-3472-4097-a8bd-07f8c33ae001.mp4
  - train      1 reps — data_btc_10s:ae802b74-a31e-4527-bc43-18dc5d767888.mp4
  - held-out   1 reps — data_btc_10s:b01ed5f5-ae94-4f8e-b097-52c3da44ee04.mp4
  - train      3 reps — data_crawl_10s:b32631e6-ee05-4f7e-a454-d2775fb44018.mp4
  - held-out   6 reps — data_crawl_10s:b4a1baa9-f386-46a7-95f5-ee55414164c5.mp4
  - train      1 reps — data_crawl_10s:b672f03b-1505-4bef-baf6-263a7cb4ac16.mp4
  - train      3 reps — data_crawl_10s:b7ecf652-7d37-4843-98ef-17b8df0f64b2.mp4
  - train      1 reps — data_btc_10s:b8587e04-130d-4c3b-99b4-ea973b527a4e.mp4
  - held-out   2 reps — data_crawl_10s:c11e517e-13fc-44aa-8bab-deaef4c97ace.mp4
  - train      4 reps — data_crawl_10s:c569697f-f000-487c-a0e4-5c24f14ffa2d.mp4
  - train      1 reps — data_btc_10s:c7fc1fc3-a7b8-46bc-859f-79c8a487d6a2.mp4
  - train      2 reps — data_crawl_10s:ca2ce3db-c5e4-462b-83d6-4df4acb39472.mp4
  - train      2 reps — data_crawl_10s:caac8484-34b4-4b4f-a8e8-bb4f1ab45d82.mp4
  - train      1 reps — data_crawl_10s:cfa8bf68-b807-4189-9ef0-744ad39d0ee8.mp4
  - train      2 reps — data_btc_10s:d0fcf8cf-f202-4fbe-8c9e-721d0b31d803.mp4
  - train      1 reps — data_crawl_10s:d3e48e1f-1531-48bd-9a06-7b5b018c47fa.mp4
  - train      5 reps — data_crawl_10s:dc6f79f3-7dd6-4398-b70b-e46a09528030.mp4
  - train      3 reps — data_btc_10s:de18b7a9-0ec9-4bf4-9f82-3bf03c171016.mp4
  - train      1 reps — data_btc_10s:de916dc5-bd95-4bcf-8789-29dc977a5374.mp4
  - train      4 reps — data_btc_10s:dfe0b80b-288f-4b06-b1b6-347b2da7ce52.mp4
  - held-out   1 reps — data_crawl_10s:ea1f5064-cfc7-4048-af0c-83d7f2d64525.mp4
  - held-out   1 reps — data_crawl_10s:eb9109c5-9623-4dc7-b0c9-a4b889c0b1b4.mp4
  - train      1 reps — data_btc_10s:ed572c9b-ca11-4d01-baed-bea0e631179e.mp4
  - train      1 reps — data_crawl_10s:f62d09cb-aadd-4417-865a-4dcd44103496.mp4
  - train      2 reps — data_crawl_10s:fb4234a7-cc47-482f-bdf4-8dc48f6c8ec8.mp4
  - train      2 reps — data_crawl_10s:fecbdbfa-a237-47d9-b758-e0bf196d098a.mp4
  - train      2 reps — data_crawl_10s:ffe9d2d8-4bd8-460d-be63-9dcabab30b10.mp4

fault: 3 videos / 10 reps

  - fault        3 reps — incorrect:Squat 2.mp4
  - fault        2 reps — incorrect:Squats 1.mp4
  - fault        5 reps — incorrect:Squats 3.mp4

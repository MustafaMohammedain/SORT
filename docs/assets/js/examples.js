/* SORT 0.1.0 · Sample outputs from QGIS 4.0.3 and spatial sequences from SORT Core. */
const DATA = {
  "qgis": "4.0.3-Norrköping",
  "layers": {
    "parcels": {
      "zigzag": {
        "layer": "parcels",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"serpentine\": true,\n        \"point_mode\": \"point_on_surface\"\n      }\n    }\n  ],\n  \"partition\": {\n    \"fields\": [\n      \"block\"\n    ]\n  },\n  \"numbering\": {\n    \"field\": \"parcel_id\",\n    \"template\": \"{@block}-P{n:02d}\",\n    \"restart_per_group\": true\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"parcels\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named parcels.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"serpentine\": True,\n        \"point_mode\": \"point_on_surface\"\n      }\n    }\n  ],\n  \"partition\": {\n    \"fields\": [\n      \"block\"\n    ]\n  },\n  \"numbering\": {\n    \"field\": \"parcel_id\",\n    \"template\": \"{@block}-P{n:02d}\",\n    \"restart_per_group\": True\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"parcels_ordered\")\nproject.addMapLayer(result)\n",
        "path": "paths = processing.run(\"sort:sequencepath\", {\n    \"INPUT\": result,\n    \"ORDER_EXPRESSION\": '\"parcel_id\"',\n    \"GROUP_EXPRESSION\": '\"block\"',\n    \"POINT_MODE\": 2,  # Point on surface\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\npaths.setName(\"Parcel paths\")\nproject.addMapLayer(paths)\n",
        "rows": [
          {
            "id": 14,
            "val": "BLK1-P01",
            "p": [
              601294,
              2601296
            ],
            "ring": [
              [
                601250,
                2601250
              ],
              [
                601338,
                2601250
              ],
              [
                601338,
                2601342
              ],
              [
                601250,
                2601342
              ],
              [
                601250,
                2601250
              ]
            ],
            "name": "Nizwa",
            "block": "BLK1"
          },
          {
            "id": 20,
            "val": "BLK1-P02",
            "p": [
              601462.2,
              2601291.4
            ],
            "ring": [
              [
                601405,
                2601250
              ],
              [
                601519.4,
                2601250
              ],
              [
                601519.4,
                2601332.8
              ],
              [
                601405,
                2601332.8
              ],
              [
                601405,
                2601250
              ]
            ],
            "name": "Salalah",
            "block": "BLK1"
          },
          {
            "id": 19,
            "val": "BLK1-P03",
            "p": [
              601597.4,
              2601302.9
            ],
            "ring": [
              [
                601560,
                2601250
              ],
              [
                601634.8,
                2601250
              ],
              [
                601634.8,
                2601355.8
              ],
              [
                601560,
                2601355.8
              ],
              [
                601560,
                2601250
              ]
            ],
            "name": "Muscat",
            "block": "BLK1"
          },
          {
            "id": 17,
            "val": "BLK1-P04",
            "p": [
              601763.4,
              2601298.3
            ],
            "ring": [
              [
                601715,
                2601250
              ],
              [
                601811.8,
                2601250
              ],
              [
                601811.8,
                2601346.6
              ],
              [
                601715,
                2601346.6
              ],
              [
                601715,
                2601250
              ]
            ],
            "name": "Sohar",
            "block": "BLK1"
          },
          {
            "id": 5,
            "val": "BLK1-P05",
            "p": [
              601759,
              2601109.5
            ],
            "ring": [
              [
                601715,
                2601075
              ],
              [
                601803,
                2601075
              ],
              [
                601803,
                2601144
              ],
              [
                601715,
                2601144
              ],
              [
                601715,
                2601075
              ]
            ],
            "name": "A1",
            "block": "BLK1"
          },
          {
            "id": 9,
            "val": "BLK1-P06",
            "p": [
              601610.6,
              2601127.9
            ],
            "ring": [
              [
                601560,
                2601075
              ],
              [
                601661.2,
                2601075
              ],
              [
                601661.2,
                2601180.8
              ],
              [
                601560,
                2601180.8
              ],
              [
                601560,
                2601075
              ]
            ],
            "name": "A2",
            "block": "BLK1"
          },
          {
            "id": 1,
            "val": "BLK1-P07",
            "p": [
              601444.6,
              2601121
            ],
            "ring": [
              [
                601405,
                2601075
              ],
              [
                601484.2,
                2601075
              ],
              [
                601484.2,
                2601167
              ],
              [
                601405,
                2601167
              ],
              [
                601405,
                2601075
              ]
            ],
            "name": "A10",
            "block": "BLK1"
          },
          {
            "id": 23,
            "val": "BLK1-P08",
            "p": [
              601305,
              2601114.1
            ],
            "ring": [
              [
                601250,
                2601075
              ],
              [
                601360,
                2601075
              ],
              [
                601360,
                2601153.2
              ],
              [
                601250,
                2601153.2
              ],
              [
                601250,
                2601075
              ]
            ],
            "name": "Sur",
            "block": "BLK1"
          },
          {
            "id": 13,
            "val": "BLK2-P01",
            "p": [
              602065,
              2601298.3
            ],
            "ring": [
              [
                602010,
                2601250
              ],
              [
                602120,
                2601250
              ],
              [
                602120,
                2601346.6
              ],
              [
                602010,
                2601346.6
              ],
              [
                602010,
                2601250
              ]
            ],
            "name": "Barka",
            "block": "BLK2"
          },
          {
            "id": 15,
            "val": "BLK2-P02",
            "p": [
              602204.6,
              2601307.5
            ],
            "ring": [
              [
                602165,
                2601250
              ],
              [
                602244.2,
                2601250
              ],
              [
                602244.2,
                2601365
              ],
              [
                602165,
                2601365
              ],
              [
                602165,
                2601250
              ]
            ],
            "name": "B10",
            "block": "BLK2"
          },
          {
            "id": 24,
            "val": "BLK2-P03",
            "p": [
              602368.4,
              2601289.1
            ],
            "ring": [
              [
                602320,
                2601250
              ],
              [
                602416.8,
                2601250
              ],
              [
                602416.8,
                2601328.2
              ],
              [
                602320,
                2601328.2
              ],
              [
                602320,
                2601250
              ]
            ],
            "name": "B2",
            "block": "BLK2"
          },
          {
            "id": 16,
            "val": "BLK2-P04",
            "p": [
              602536.6,
              2601296
            ],
            "ring": [
              [
                602475,
                2601250
              ],
              [
                602598.2,
                2601250
              ],
              [
                602598.2,
                2601342
              ],
              [
                602475,
                2601342
              ],
              [
                602475,
                2601250
              ]
            ],
            "name": "Seeb",
            "block": "BLK2"
          },
          {
            "id": 4,
            "val": "BLK2-P05",
            "p": [
              602514.6,
              2601114.1
            ],
            "ring": [
              [
                602475,
                2601075
              ],
              [
                602554.2,
                2601075
              ],
              [
                602554.2,
                2601153.2
              ],
              [
                602475,
                2601153.2
              ],
              [
                602475,
                2601075
              ]
            ],
            "name": "Quriyat",
            "block": "BLK2"
          },
          {
            "id": 6,
            "val": "BLK2-P06",
            "p": [
              602364,
              2601134.8
            ],
            "ring": [
              [
                602320,
                2601075
              ],
              [
                602408,
                2601075
              ],
              [
                602408,
                2601194.6
              ],
              [
                602320,
                2601194.6
              ],
              [
                602320,
                2601075
              ]
            ],
            "name": "Amerat",
            "block": "BLK2"
          },
          {
            "id": 11,
            "val": "BLK2-P07",
            "p": [
              602215.6,
              2601127.9
            ],
            "ring": [
              [
                602165,
                2601075
              ],
              [
                602266.2,
                2601075
              ],
              [
                602266.2,
                2601180.8
              ],
              [
                602165,
                2601180.8
              ],
              [
                602165,
                2601075
              ]
            ],
            "name": "Bawshar",
            "block": "BLK2"
          },
          {
            "id": 22,
            "val": "BLK2-P08",
            "p": [
              602047.4,
              2601116.4
            ],
            "ring": [
              [
                602010,
                2601075
              ],
              [
                602084.8,
                2601075
              ],
              [
                602084.8,
                2601157.8
              ],
              [
                602010,
                2601157.8
              ],
              [
                602010,
                2601075
              ]
            ],
            "name": "Muttrah",
            "block": "BLK2"
          },
          {
            "id": 12,
            "val": "BLK3-P01",
            "p": [
              602818.4,
              2601298.3
            ],
            "ring": [
              [
                602770,
                2601250
              ],
              [
                602866.8,
                2601250
              ],
              [
                602866.8,
                2601346.6
              ],
              [
                602770,
                2601346.6
              ],
              [
                602770,
                2601250
              ]
            ],
            "name": "Ibri",
            "block": "BLK3"
          },
          {
            "id": 18,
            "val": "BLK3-P02",
            "p": [
              602980,
              2601291.4
            ],
            "ring": [
              [
                602925,
                2601250
              ],
              [
                603035,
                2601250
              ],
              [
                603035,
                2601332.8
              ],
              [
                602925,
                2601332.8
              ],
              [
                602925,
                2601250
              ]
            ],
            "name": "Bahla",
            "block": "BLK3"
          },
          {
            "id": 2,
            "val": "BLK3-P03",
            "p": [
              603139.4,
              2601307.5
            ],
            "ring": [
              [
                603080,
                2601250
              ],
              [
                603198.8,
                2601250
              ],
              [
                603198.8,
                2601365
              ],
              [
                603080,
                2601365
              ],
              [
                603080,
                2601250
              ]
            ],
            "name": "Ibra",
            "block": "BLK3"
          },
          {
            "id": 10,
            "val": "BLK3-P04",
            "p": [
              603274.6,
              2601296
            ],
            "ring": [
              [
                603235,
                2601250
              ],
              [
                603314.2,
                2601250
              ],
              [
                603314.2,
                2601342
              ],
              [
                603235,
                2601342
              ],
              [
                603235,
                2601250
              ]
            ],
            "name": "Samail",
            "block": "BLK3"
          },
          {
            "id": 7,
            "val": "BLK3-P05",
            "p": [
              603296.6,
              2601127.9
            ],
            "ring": [
              [
                603235,
                2601075
              ],
              [
                603358.2,
                2601075
              ],
              [
                603358.2,
                2601180.8
              ],
              [
                603235,
                2601180.8
              ],
              [
                603235,
                2601075
              ]
            ],
            "name": "Suwaiq",
            "block": "BLK3"
          },
          {
            "id": 3,
            "val": "BLK3-P06",
            "p": [
              603128.4,
              2601121
            ],
            "ring": [
              [
                603080,
                2601075
              ],
              [
                603176.8,
                2601075
              ],
              [
                603176.8,
                2601167
              ],
              [
                603080,
                2601167
              ],
              [
                603080,
                2601075
              ]
            ],
            "name": "Musannah",
            "block": "BLK3"
          },
          {
            "id": 8,
            "val": "BLK3-P07",
            "p": [
              602975.6,
              2601127.9
            ],
            "ring": [
              [
                602925,
                2601075
              ],
              [
                603026.2,
                2601075
              ],
              [
                603026.2,
                2601180.8
              ],
              [
                602925,
                2601180.8
              ],
              [
                602925,
                2601075
              ]
            ],
            "name": "Liwa",
            "block": "BLK3"
          },
          {
            "id": 21,
            "val": "BLK3-P08",
            "p": [
              602814,
              2601114.1
            ],
            "ring": [
              [
                602770,
                2601075
              ],
              [
                602858,
                2601075
              ],
              [
                602858,
                2601153.2
              ],
              [
                602770,
                2601153.2
              ],
              [
                602770,
                2601075
              ]
            ],
            "name": "Shinas",
            "block": "BLK3"
          }
        ]
      },
      "reading": {
        "layer": "parcels",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"serpentine\": false,\n        \"point_mode\": \"point_on_surface\"\n      }\n    }\n  ],\n  \"partition\": {\n    \"fields\": [\n      \"block\"\n    ]\n  },\n  \"numbering\": {\n    \"field\": \"parcel_id\",\n    \"template\": \"{@block}-P{n:02d}\",\n    \"restart_per_group\": true\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"parcels\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named parcels.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"serpentine\": False,\n        \"point_mode\": \"point_on_surface\"\n      }\n    }\n  ],\n  \"partition\": {\n    \"fields\": [\n      \"block\"\n    ]\n  },\n  \"numbering\": {\n    \"field\": \"parcel_id\",\n    \"template\": \"{@block}-P{n:02d}\",\n    \"restart_per_group\": True\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"parcels_ordered\")\nproject.addMapLayer(result)\n",
        "path": "paths = processing.run(\"sort:sequencepath\", {\n    \"INPUT\": result,\n    \"ORDER_EXPRESSION\": '\"parcel_id\"',\n    \"GROUP_EXPRESSION\": '\"block\"',\n    \"POINT_MODE\": 2,  # Point on surface\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\npaths.setName(\"Parcel paths\")\nproject.addMapLayer(paths)\n",
        "rows": [
          {
            "id": 14,
            "val": "BLK1-P01",
            "p": [
              601294,
              2601296
            ],
            "ring": [
              [
                601250,
                2601250
              ],
              [
                601338,
                2601250
              ],
              [
                601338,
                2601342
              ],
              [
                601250,
                2601342
              ],
              [
                601250,
                2601250
              ]
            ],
            "name": "Nizwa",
            "block": "BLK1"
          },
          {
            "id": 20,
            "val": "BLK1-P02",
            "p": [
              601462.2,
              2601291.4
            ],
            "ring": [
              [
                601405,
                2601250
              ],
              [
                601519.4,
                2601250
              ],
              [
                601519.4,
                2601332.8
              ],
              [
                601405,
                2601332.8
              ],
              [
                601405,
                2601250
              ]
            ],
            "name": "Salalah",
            "block": "BLK1"
          },
          {
            "id": 19,
            "val": "BLK1-P03",
            "p": [
              601597.4,
              2601302.9
            ],
            "ring": [
              [
                601560,
                2601250
              ],
              [
                601634.8,
                2601250
              ],
              [
                601634.8,
                2601355.8
              ],
              [
                601560,
                2601355.8
              ],
              [
                601560,
                2601250
              ]
            ],
            "name": "Muscat",
            "block": "BLK1"
          },
          {
            "id": 17,
            "val": "BLK1-P04",
            "p": [
              601763.4,
              2601298.3
            ],
            "ring": [
              [
                601715,
                2601250
              ],
              [
                601811.8,
                2601250
              ],
              [
                601811.8,
                2601346.6
              ],
              [
                601715,
                2601346.6
              ],
              [
                601715,
                2601250
              ]
            ],
            "name": "Sohar",
            "block": "BLK1"
          },
          {
            "id": 23,
            "val": "BLK1-P05",
            "p": [
              601305,
              2601114.1
            ],
            "ring": [
              [
                601250,
                2601075
              ],
              [
                601360,
                2601075
              ],
              [
                601360,
                2601153.2
              ],
              [
                601250,
                2601153.2
              ],
              [
                601250,
                2601075
              ]
            ],
            "name": "Sur",
            "block": "BLK1"
          },
          {
            "id": 1,
            "val": "BLK1-P06",
            "p": [
              601444.6,
              2601121
            ],
            "ring": [
              [
                601405,
                2601075
              ],
              [
                601484.2,
                2601075
              ],
              [
                601484.2,
                2601167
              ],
              [
                601405,
                2601167
              ],
              [
                601405,
                2601075
              ]
            ],
            "name": "A10",
            "block": "BLK1"
          },
          {
            "id": 9,
            "val": "BLK1-P07",
            "p": [
              601610.6,
              2601127.9
            ],
            "ring": [
              [
                601560,
                2601075
              ],
              [
                601661.2,
                2601075
              ],
              [
                601661.2,
                2601180.8
              ],
              [
                601560,
                2601180.8
              ],
              [
                601560,
                2601075
              ]
            ],
            "name": "A2",
            "block": "BLK1"
          },
          {
            "id": 5,
            "val": "BLK1-P08",
            "p": [
              601759,
              2601109.5
            ],
            "ring": [
              [
                601715,
                2601075
              ],
              [
                601803,
                2601075
              ],
              [
                601803,
                2601144
              ],
              [
                601715,
                2601144
              ],
              [
                601715,
                2601075
              ]
            ],
            "name": "A1",
            "block": "BLK1"
          },
          {
            "id": 13,
            "val": "BLK2-P01",
            "p": [
              602065,
              2601298.3
            ],
            "ring": [
              [
                602010,
                2601250
              ],
              [
                602120,
                2601250
              ],
              [
                602120,
                2601346.6
              ],
              [
                602010,
                2601346.6
              ],
              [
                602010,
                2601250
              ]
            ],
            "name": "Barka",
            "block": "BLK2"
          },
          {
            "id": 15,
            "val": "BLK2-P02",
            "p": [
              602204.6,
              2601307.5
            ],
            "ring": [
              [
                602165,
                2601250
              ],
              [
                602244.2,
                2601250
              ],
              [
                602244.2,
                2601365
              ],
              [
                602165,
                2601365
              ],
              [
                602165,
                2601250
              ]
            ],
            "name": "B10",
            "block": "BLK2"
          },
          {
            "id": 24,
            "val": "BLK2-P03",
            "p": [
              602368.4,
              2601289.1
            ],
            "ring": [
              [
                602320,
                2601250
              ],
              [
                602416.8,
                2601250
              ],
              [
                602416.8,
                2601328.2
              ],
              [
                602320,
                2601328.2
              ],
              [
                602320,
                2601250
              ]
            ],
            "name": "B2",
            "block": "BLK2"
          },
          {
            "id": 16,
            "val": "BLK2-P04",
            "p": [
              602536.6,
              2601296
            ],
            "ring": [
              [
                602475,
                2601250
              ],
              [
                602598.2,
                2601250
              ],
              [
                602598.2,
                2601342
              ],
              [
                602475,
                2601342
              ],
              [
                602475,
                2601250
              ]
            ],
            "name": "Seeb",
            "block": "BLK2"
          },
          {
            "id": 22,
            "val": "BLK2-P05",
            "p": [
              602047.4,
              2601116.4
            ],
            "ring": [
              [
                602010,
                2601075
              ],
              [
                602084.8,
                2601075
              ],
              [
                602084.8,
                2601157.8
              ],
              [
                602010,
                2601157.8
              ],
              [
                602010,
                2601075
              ]
            ],
            "name": "Muttrah",
            "block": "BLK2"
          },
          {
            "id": 11,
            "val": "BLK2-P06",
            "p": [
              602215.6,
              2601127.9
            ],
            "ring": [
              [
                602165,
                2601075
              ],
              [
                602266.2,
                2601075
              ],
              [
                602266.2,
                2601180.8
              ],
              [
                602165,
                2601180.8
              ],
              [
                602165,
                2601075
              ]
            ],
            "name": "Bawshar",
            "block": "BLK2"
          },
          {
            "id": 6,
            "val": "BLK2-P07",
            "p": [
              602364,
              2601134.8
            ],
            "ring": [
              [
                602320,
                2601075
              ],
              [
                602408,
                2601075
              ],
              [
                602408,
                2601194.6
              ],
              [
                602320,
                2601194.6
              ],
              [
                602320,
                2601075
              ]
            ],
            "name": "Amerat",
            "block": "BLK2"
          },
          {
            "id": 4,
            "val": "BLK2-P08",
            "p": [
              602514.6,
              2601114.1
            ],
            "ring": [
              [
                602475,
                2601075
              ],
              [
                602554.2,
                2601075
              ],
              [
                602554.2,
                2601153.2
              ],
              [
                602475,
                2601153.2
              ],
              [
                602475,
                2601075
              ]
            ],
            "name": "Quriyat",
            "block": "BLK2"
          },
          {
            "id": 12,
            "val": "BLK3-P01",
            "p": [
              602818.4,
              2601298.3
            ],
            "ring": [
              [
                602770,
                2601250
              ],
              [
                602866.8,
                2601250
              ],
              [
                602866.8,
                2601346.6
              ],
              [
                602770,
                2601346.6
              ],
              [
                602770,
                2601250
              ]
            ],
            "name": "Ibri",
            "block": "BLK3"
          },
          {
            "id": 18,
            "val": "BLK3-P02",
            "p": [
              602980,
              2601291.4
            ],
            "ring": [
              [
                602925,
                2601250
              ],
              [
                603035,
                2601250
              ],
              [
                603035,
                2601332.8
              ],
              [
                602925,
                2601332.8
              ],
              [
                602925,
                2601250
              ]
            ],
            "name": "Bahla",
            "block": "BLK3"
          },
          {
            "id": 2,
            "val": "BLK3-P03",
            "p": [
              603139.4,
              2601307.5
            ],
            "ring": [
              [
                603080,
                2601250
              ],
              [
                603198.8,
                2601250
              ],
              [
                603198.8,
                2601365
              ],
              [
                603080,
                2601365
              ],
              [
                603080,
                2601250
              ]
            ],
            "name": "Ibra",
            "block": "BLK3"
          },
          {
            "id": 10,
            "val": "BLK3-P04",
            "p": [
              603274.6,
              2601296
            ],
            "ring": [
              [
                603235,
                2601250
              ],
              [
                603314.2,
                2601250
              ],
              [
                603314.2,
                2601342
              ],
              [
                603235,
                2601342
              ],
              [
                603235,
                2601250
              ]
            ],
            "name": "Samail",
            "block": "BLK3"
          },
          {
            "id": 21,
            "val": "BLK3-P05",
            "p": [
              602814,
              2601114.1
            ],
            "ring": [
              [
                602770,
                2601075
              ],
              [
                602858,
                2601075
              ],
              [
                602858,
                2601153.2
              ],
              [
                602770,
                2601153.2
              ],
              [
                602770,
                2601075
              ]
            ],
            "name": "Shinas",
            "block": "BLK3"
          },
          {
            "id": 8,
            "val": "BLK3-P06",
            "p": [
              602975.6,
              2601127.9
            ],
            "ring": [
              [
                602925,
                2601075
              ],
              [
                603026.2,
                2601075
              ],
              [
                603026.2,
                2601180.8
              ],
              [
                602925,
                2601180.8
              ],
              [
                602925,
                2601075
              ]
            ],
            "name": "Liwa",
            "block": "BLK3"
          },
          {
            "id": 3,
            "val": "BLK3-P07",
            "p": [
              603128.4,
              2601121
            ],
            "ring": [
              [
                603080,
                2601075
              ],
              [
                603176.8,
                2601075
              ],
              [
                603176.8,
                2601167
              ],
              [
                603080,
                2601167
              ],
              [
                603080,
                2601075
              ]
            ],
            "name": "Musannah",
            "block": "BLK3"
          },
          {
            "id": 7,
            "val": "BLK3-P08",
            "p": [
              603296.6,
              2601127.9
            ],
            "ring": [
              [
                603235,
                2601075
              ],
              [
                603358.2,
                2601075
              ],
              [
                603358.2,
                2601180.8
              ],
              [
                603235,
                2601180.8
              ],
              [
                603235,
                2601075
              ]
            ],
            "name": "Suwaiq",
            "block": "BLK3"
          }
        ]
      }
    },
    "sheets": {
      "zigzag": {
        "layer": "rotated_map_sheets",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"axis\": \"rows\",\n        \"serpentine\": true,\n        \"rotation\": 25.0\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"sheet_no\",\n    \"template\": \"S{n:02d}\"\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"rotated_map_sheets\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named rotated_map_sheets.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"axis\": \"rows\",\n        \"serpentine\": True,\n        \"rotation\": 25.0\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"sheet_no\",\n    \"template\": \"S{n:02d}\"\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"rotated_map_sheets_ordered\")\nproject.addMapLayer(result)\n",
        "path": "",
        "rows": [
          {
            "id": 29,
            "val": "S01",
            "p": [
              599536.38,
              2601418.56
            ],
            "ring": [
              [
                599504.94,
                2601332.18
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599567.82,
                2601504.94
              ],
              [
                599450,
                2601450
              ],
              [
                599504.94,
                2601332.18
              ]
            ],
            "sheet_code": "S-01-01",
            "row_hint": 1,
            "col_hint": 1
          },
          {
            "id": 46,
            "val": "S02",
            "p": [
              599654.2,
              2601473.501
            ],
            "ring": [
              [
                599622.76,
                2601387.12
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599685.64,
                2601559.881
              ],
              [
                599567.82,
                2601504.94
              ],
              [
                599622.76,
                2601387.12
              ]
            ],
            "sheet_code": "S-01-02",
            "row_hint": 1,
            "col_hint": 2
          },
          {
            "id": 36,
            "val": "S03",
            "p": [
              599772.02,
              2601528.441
            ],
            "ring": [
              [
                599740.58,
                2601442.061
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599803.46,
                2601614.821
              ],
              [
                599685.64,
                2601559.881
              ],
              [
                599740.58,
                2601442.061
              ]
            ],
            "sheet_code": "S-01-03",
            "row_hint": 1,
            "col_hint": 3
          },
          {
            "id": 10,
            "val": "S04",
            "p": [
              599889.84,
              2601583.381
            ],
            "ring": [
              [
                599858.4,
                2601497.001
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                599921.28,
                2601669.761
              ],
              [
                599803.46,
                2601614.821
              ],
              [
                599858.4,
                2601497.001
              ]
            ],
            "sheet_code": "S-01-04",
            "row_hint": 1,
            "col_hint": 4
          },
          {
            "id": 12,
            "val": "S05",
            "p": [
              600007.66,
              2601638.322
            ],
            "ring": [
              [
                599976.22,
                2601551.941
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                600039.1,
                2601724.702
              ],
              [
                599921.28,
                2601669.761
              ],
              [
                599976.22,
                2601551.941
              ]
            ],
            "sheet_code": "S-01-05",
            "row_hint": 1,
            "col_hint": 5
          },
          {
            "id": 39,
            "val": "S06",
            "p": [
              600125.48,
              2601693.262
            ],
            "ring": [
              [
                600094.04,
                2601606.882
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600156.92,
                2601779.642
              ],
              [
                600039.1,
                2601724.702
              ],
              [
                600094.04,
                2601606.882
              ]
            ],
            "sheet_code": "S-01-06",
            "row_hint": 1,
            "col_hint": 6
          },
          {
            "id": 41,
            "val": "S07",
            "p": [
              600243.3,
              2601748.202
            ],
            "ring": [
              [
                600211.86,
                2601661.822
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600274.74,
                2601834.583
              ],
              [
                600156.92,
                2601779.642
              ],
              [
                600211.86,
                2601661.822
              ]
            ],
            "sheet_code": "S-01-07",
            "row_hint": 1,
            "col_hint": 7
          },
          {
            "id": 47,
            "val": "S08",
            "p": [
              600361.12,
              2601803.143
            ],
            "ring": [
              [
                600329.68,
                2601716.763
              ],
              [
                600447.5,
                2601771.703
              ],
              [
                600392.56,
                2601889.523
              ],
              [
                600274.74,
                2601834.583
              ],
              [
                600329.68,
                2601716.763
              ]
            ],
            "sheet_code": "S-01-08",
            "row_hint": 1,
            "col_hint": 8
          },
          {
            "id": 44,
            "val": "S09",
            "p": [
              600416.061,
              2601685.323
            ],
            "ring": [
              [
                600384.621,
                2601598.943
              ],
              [
                600502.441,
                2601653.883
              ],
              [
                600447.5,
                2601771.703
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600384.621,
                2601598.943
              ]
            ],
            "sheet_code": "S-02-08",
            "row_hint": 2,
            "col_hint": 8
          },
          {
            "id": 43,
            "val": "S10",
            "p": [
              600298.24,
              2601630.383
            ],
            "ring": [
              [
                600266.801,
                2601544.002
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600266.801,
                2601544.002
              ]
            ],
            "sheet_code": "S-02-07",
            "row_hint": 2,
            "col_hint": 7
          },
          {
            "id": 33,
            "val": "S11",
            "p": [
              600180.421,
              2601575.442
            ],
            "ring": [
              [
                600148.981,
                2601489.062
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                600148.981,
                2601489.062
              ]
            ],
            "sheet_code": "S-02-06",
            "row_hint": 2,
            "col_hint": 6
          },
          {
            "id": 9,
            "val": "S12",
            "p": [
              600062.6,
              2601520.502
            ],
            "ring": [
              [
                600031.161,
                2601434.121
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                600031.161,
                2601434.121
              ]
            ],
            "sheet_code": "S-02-05",
            "row_hint": 2,
            "col_hint": 5
          },
          {
            "id": 15,
            "val": "S13",
            "p": [
              599944.781,
              2601465.561
            ],
            "ring": [
              [
                599913.341,
                2601379.181
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599913.341,
                2601379.181
              ]
            ],
            "sheet_code": "S-02-04",
            "row_hint": 2,
            "col_hint": 4
          },
          {
            "id": 4,
            "val": "S14",
            "p": [
              599826.96,
              2601410.621
            ],
            "ring": [
              [
                599795.521,
                2601324.241
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599795.521,
                2601324.241
              ]
            ],
            "sheet_code": "S-02-03",
            "row_hint": 2,
            "col_hint": 3
          },
          {
            "id": 6,
            "val": "S15",
            "p": [
              599709.14,
              2601355.68
            ],
            "ring": [
              [
                599677.701,
                2601269.3
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599677.701,
                2601269.3
              ]
            ],
            "sheet_code": "S-02-02",
            "row_hint": 2,
            "col_hint": 2
          },
          {
            "id": 42,
            "val": "S16",
            "p": [
              599591.32,
              2601300.74
            ],
            "ring": [
              [
                599559.881,
                2601214.36
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599504.94,
                2601332.18
              ],
              [
                599559.881,
                2601214.36
              ]
            ],
            "sheet_code": "S-02-01",
            "row_hint": 2,
            "col_hint": 1
          },
          {
            "id": 31,
            "val": "S17",
            "p": [
              599646.261,
              2601182.92
            ],
            "ring": [
              [
                599614.821,
                2601096.54
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599559.881,
                2601214.36
              ],
              [
                599614.821,
                2601096.54
              ]
            ],
            "sheet_code": "S-03-01",
            "row_hint": 3,
            "col_hint": 1
          },
          {
            "id": 45,
            "val": "S18",
            "p": [
              599764.081,
              2601237.86
            ],
            "ring": [
              [
                599732.641,
                2601151.48
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599732.641,
                2601151.48
              ]
            ],
            "sheet_code": "S-03-02",
            "row_hint": 3,
            "col_hint": 2
          },
          {
            "id": 19,
            "val": "S19",
            "p": [
              599881.901,
              2601292.801
            ],
            "ring": [
              [
                599850.461,
                2601206.421
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599850.461,
                2601206.421
              ]
            ],
            "sheet_code": "S-03-03",
            "row_hint": 3,
            "col_hint": 3
          },
          {
            "id": 30,
            "val": "S20",
            "p": [
              599999.721,
              2601347.741
            ],
            "ring": [
              [
                599968.281,
                2601261.361
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599968.281,
                2601261.361
              ]
            ],
            "sheet_code": "S-03-04",
            "row_hint": 3,
            "col_hint": 4
          },
          {
            "id": 25,
            "val": "S21",
            "p": [
              600117.541,
              2601402.681
            ],
            "ring": [
              [
                600086.101,
                2601316.301
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                600086.101,
                2601316.301
              ]
            ],
            "sheet_code": "S-03-05",
            "row_hint": 3,
            "col_hint": 5
          },
          {
            "id": 5,
            "val": "S22",
            "p": [
              600235.361,
              2601457.622
            ],
            "ring": [
              [
                600203.921,
                2601371.242
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600203.921,
                2601371.242
              ]
            ],
            "sheet_code": "S-03-06",
            "row_hint": 3,
            "col_hint": 6
          },
          {
            "id": 26,
            "val": "S23",
            "p": [
              600353.181,
              2601512.562
            ],
            "ring": [
              [
                600321.741,
                2601426.182
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600321.741,
                2601426.182
              ]
            ],
            "sheet_code": "S-03-07",
            "row_hint": 3,
            "col_hint": 7
          },
          {
            "id": 2,
            "val": "S24",
            "p": [
              600471.001,
              2601567.503
            ],
            "ring": [
              [
                600439.561,
                2601481.123
              ],
              [
                600557.381,
                2601536.063
              ],
              [
                600502.441,
                2601653.883
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600439.561,
                2601481.123
              ]
            ],
            "sheet_code": "S-03-08",
            "row_hint": 3,
            "col_hint": 8
          },
          {
            "id": 20,
            "val": "S25",
            "p": [
              600525.941,
              2601449.683
            ],
            "ring": [
              [
                600494.502,
                2601363.303
              ],
              [
                600612.322,
                2601418.243
              ],
              [
                600557.381,
                2601536.063
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600494.502,
                2601363.303
              ]
            ],
            "sheet_code": "S-04-08",
            "row_hint": 4,
            "col_hint": 8
          },
          {
            "id": 7,
            "val": "S26",
            "p": [
              600408.122,
              2601394.742
            ],
            "ring": [
              [
                600376.682,
                2601308.362
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600376.682,
                2601308.362
              ]
            ],
            "sheet_code": "S-04-07",
            "row_hint": 4,
            "col_hint": 7
          },
          {
            "id": 1,
            "val": "S27",
            "p": [
              600290.301,
              2601339.802
            ],
            "ring": [
              [
                600258.862,
                2601253.422
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600258.862,
                2601253.422
              ]
            ],
            "sheet_code": "S-04-06",
            "row_hint": 4,
            "col_hint": 6
          },
          {
            "id": 17,
            "val": "S28",
            "p": [
              600172.482,
              2601284.861
            ],
            "ring": [
              [
                600141.042,
                2601198.481
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                600141.042,
                2601198.481
              ]
            ],
            "sheet_code": "S-04-05",
            "row_hint": 4,
            "col_hint": 5
          },
          {
            "id": 37,
            "val": "S29",
            "p": [
              600054.661,
              2601229.921
            ],
            "ring": [
              [
                600023.222,
                2601143.541
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                600023.222,
                2601143.541
              ]
            ],
            "sheet_code": "S-04-04",
            "row_hint": 4,
            "col_hint": 4
          },
          {
            "id": 14,
            "val": "S30",
            "p": [
              599936.841,
              2601174.981
            ],
            "ring": [
              [
                599905.402,
                2601088.601
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599905.402,
                2601088.601
              ]
            ],
            "sheet_code": "S-04-03",
            "row_hint": 4,
            "col_hint": 3
          },
          {
            "id": 24,
            "val": "S31",
            "p": [
              599819.021,
              2601120.041
            ],
            "ring": [
              [
                599787.582,
                2601033.66
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599787.582,
                2601033.66
              ]
            ],
            "sheet_code": "S-04-02",
            "row_hint": 4,
            "col_hint": 2
          },
          {
            "id": 3,
            "val": "S32",
            "p": [
              599701.201,
              2601065.1
            ],
            "ring": [
              [
                599669.761,
                2600978.72
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599614.821,
                2601096.54
              ],
              [
                599669.761,
                2600978.72
              ]
            ],
            "sheet_code": "S-04-01",
            "row_hint": 4,
            "col_hint": 1
          },
          {
            "id": 22,
            "val": "S33",
            "p": [
              599756.142,
              2600947.28
            ],
            "ring": [
              [
                599724.702,
                2600860.9
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599669.761,
                2600978.72
              ],
              [
                599724.702,
                2600860.9
              ]
            ],
            "sheet_code": "S-05-01",
            "row_hint": 5,
            "col_hint": 1
          },
          {
            "id": 16,
            "val": "S34",
            "p": [
              599873.962,
              2601002.22
            ],
            "ring": [
              [
                599842.522,
                2600915.84
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599842.522,
                2600915.84
              ]
            ],
            "sheet_code": "S-05-02",
            "row_hint": 5,
            "col_hint": 2
          },
          {
            "id": 40,
            "val": "S35",
            "p": [
              599991.782,
              2601057.161
            ],
            "ring": [
              [
                599960.342,
                2600970.781
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599960.342,
                2600970.781
              ]
            ],
            "sheet_code": "S-05-03",
            "row_hint": 5,
            "col_hint": 3
          },
          {
            "id": 11,
            "val": "S36",
            "p": [
              600109.602,
              2601112.101
            ],
            "ring": [
              [
                600078.162,
                2601025.721
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                600078.162,
                2601025.721
              ]
            ],
            "sheet_code": "S-05-04",
            "row_hint": 5,
            "col_hint": 4
          },
          {
            "id": 23,
            "val": "S37",
            "p": [
              600227.422,
              2601167.042
            ],
            "ring": [
              [
                600195.982,
                2601080.661
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600195.982,
                2601080.661
              ]
            ],
            "sheet_code": "S-05-05",
            "row_hint": 5,
            "col_hint": 5
          },
          {
            "id": 38,
            "val": "S38",
            "p": [
              600345.242,
              2601221.982
            ],
            "ring": [
              [
                600313.802,
                2601135.602
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600313.802,
                2601135.602
              ]
            ],
            "sheet_code": "S-05-06",
            "row_hint": 5,
            "col_hint": 6
          },
          {
            "id": 34,
            "val": "S39",
            "p": [
              600463.062,
              2601276.923
            ],
            "ring": [
              [
                600431.622,
                2601190.542
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600431.622,
                2601190.542
              ]
            ],
            "sheet_code": "S-05-07",
            "row_hint": 5,
            "col_hint": 7
          },
          {
            "id": 8,
            "val": "S40",
            "p": [
              600580.882,
              2601331.863
            ],
            "ring": [
              [
                600549.442,
                2601245.483
              ],
              [
                600667.262,
                2601300.423
              ],
              [
                600612.322,
                2601418.243
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600549.442,
                2601245.483
              ]
            ],
            "sheet_code": "S-05-08",
            "row_hint": 5,
            "col_hint": 8
          },
          {
            "id": 27,
            "val": "S41",
            "p": [
              600635.822,
              2601214.043
            ],
            "ring": [
              [
                600604.382,
                2601127.663
              ],
              [
                600722.202,
                2601182.603
              ],
              [
                600667.262,
                2601300.423
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600604.382,
                2601127.663
              ]
            ],
            "sheet_code": "S-06-08",
            "row_hint": 6,
            "col_hint": 8
          },
          {
            "id": 21,
            "val": "S42",
            "p": [
              600518.002,
              2601159.103
            ],
            "ring": [
              [
                600486.562,
                2601072.722
              ],
              [
                600604.382,
                2601127.663
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600486.562,
                2601072.722
              ]
            ],
            "sheet_code": "S-06-07",
            "row_hint": 6,
            "col_hint": 7
          },
          {
            "id": 35,
            "val": "S43",
            "p": [
              600400.182,
              2601104.162
            ],
            "ring": [
              [
                600368.742,
                2601017.782
              ],
              [
                600486.562,
                2601072.722
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600368.742,
                2601017.782
              ]
            ],
            "sheet_code": "S-06-06",
            "row_hint": 6,
            "col_hint": 6
          },
          {
            "id": 28,
            "val": "S44",
            "p": [
              600282.362,
              2601049.221
            ],
            "ring": [
              [
                600250.922,
                2600962.841
              ],
              [
                600368.742,
                2601017.782
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600250.922,
                2600962.841
              ]
            ],
            "sheet_code": "S-06-05",
            "row_hint": 6,
            "col_hint": 5
          },
          {
            "id": 13,
            "val": "S45",
            "p": [
              600164.542,
              2600994.281
            ],
            "ring": [
              [
                600133.102,
                2600907.901
              ],
              [
                600250.922,
                2600962.841
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                600133.102,
                2600907.901
              ]
            ],
            "sheet_code": "S-06-04",
            "row_hint": 6,
            "col_hint": 4
          },
          {
            "id": 32,
            "val": "S46",
            "p": [
              600046.722,
              2600939.341
            ],
            "ring": [
              [
                600015.282,
                2600852.961
              ],
              [
                600133.102,
                2600907.901
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                600015.282,
                2600852.961
              ]
            ],
            "sheet_code": "S-06-03",
            "row_hint": 6,
            "col_hint": 3
          },
          {
            "id": 18,
            "val": "S47",
            "p": [
              599928.902,
              2600884.4
            ],
            "ring": [
              [
                599897.462,
                2600798.02
              ],
              [
                600015.282,
                2600852.961
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599897.462,
                2600798.02
              ]
            ],
            "sheet_code": "S-06-02",
            "row_hint": 6,
            "col_hint": 2
          },
          {
            "id": 48,
            "val": "S48",
            "p": [
              599811.082,
              2600829.46
            ],
            "ring": [
              [
                599779.642,
                2600743.08
              ],
              [
                599897.462,
                2600798.02
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599724.702,
                2600860.9
              ],
              [
                599779.642,
                2600743.08
              ]
            ],
            "sheet_code": "S-06-01",
            "row_hint": 6,
            "col_hint": 1
          }
        ]
      },
      "reading": {
        "layer": "rotated_map_sheets",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"axis\": \"rows\",\n        \"serpentine\": false,\n        \"rotation\": 25.0\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"sheet_no\",\n    \"template\": \"S{n:02d}\"\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"rotated_map_sheets\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named rotated_map_sheets.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"reading_order\",\n      \"params\": {\n        \"start_corner\": \"TL\",\n        \"axis\": \"rows\",\n        \"serpentine\": False,\n        \"rotation\": 25.0\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"sheet_no\",\n    \"template\": \"S{n:02d}\"\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"rotated_map_sheets_ordered\")\nproject.addMapLayer(result)\n",
        "path": "",
        "rows": [
          {
            "id": 29,
            "val": "S01",
            "p": [
              599536.38,
              2601418.56
            ],
            "ring": [
              [
                599504.94,
                2601332.18
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599567.82,
                2601504.94
              ],
              [
                599450,
                2601450
              ],
              [
                599504.94,
                2601332.18
              ]
            ],
            "sheet_code": "S-01-01",
            "row_hint": 1,
            "col_hint": 1
          },
          {
            "id": 46,
            "val": "S02",
            "p": [
              599654.2,
              2601473.501
            ],
            "ring": [
              [
                599622.76,
                2601387.12
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599685.64,
                2601559.881
              ],
              [
                599567.82,
                2601504.94
              ],
              [
                599622.76,
                2601387.12
              ]
            ],
            "sheet_code": "S-01-02",
            "row_hint": 1,
            "col_hint": 2
          },
          {
            "id": 36,
            "val": "S03",
            "p": [
              599772.02,
              2601528.441
            ],
            "ring": [
              [
                599740.58,
                2601442.061
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599803.46,
                2601614.821
              ],
              [
                599685.64,
                2601559.881
              ],
              [
                599740.58,
                2601442.061
              ]
            ],
            "sheet_code": "S-01-03",
            "row_hint": 1,
            "col_hint": 3
          },
          {
            "id": 10,
            "val": "S04",
            "p": [
              599889.84,
              2601583.381
            ],
            "ring": [
              [
                599858.4,
                2601497.001
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                599921.28,
                2601669.761
              ],
              [
                599803.46,
                2601614.821
              ],
              [
                599858.4,
                2601497.001
              ]
            ],
            "sheet_code": "S-01-04",
            "row_hint": 1,
            "col_hint": 4
          },
          {
            "id": 12,
            "val": "S05",
            "p": [
              600007.66,
              2601638.322
            ],
            "ring": [
              [
                599976.22,
                2601551.941
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                600039.1,
                2601724.702
              ],
              [
                599921.28,
                2601669.761
              ],
              [
                599976.22,
                2601551.941
              ]
            ],
            "sheet_code": "S-01-05",
            "row_hint": 1,
            "col_hint": 5
          },
          {
            "id": 39,
            "val": "S06",
            "p": [
              600125.48,
              2601693.262
            ],
            "ring": [
              [
                600094.04,
                2601606.882
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600156.92,
                2601779.642
              ],
              [
                600039.1,
                2601724.702
              ],
              [
                600094.04,
                2601606.882
              ]
            ],
            "sheet_code": "S-01-06",
            "row_hint": 1,
            "col_hint": 6
          },
          {
            "id": 41,
            "val": "S07",
            "p": [
              600243.3,
              2601748.202
            ],
            "ring": [
              [
                600211.86,
                2601661.822
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600274.74,
                2601834.583
              ],
              [
                600156.92,
                2601779.642
              ],
              [
                600211.86,
                2601661.822
              ]
            ],
            "sheet_code": "S-01-07",
            "row_hint": 1,
            "col_hint": 7
          },
          {
            "id": 47,
            "val": "S08",
            "p": [
              600361.12,
              2601803.143
            ],
            "ring": [
              [
                600329.68,
                2601716.763
              ],
              [
                600447.5,
                2601771.703
              ],
              [
                600392.56,
                2601889.523
              ],
              [
                600274.74,
                2601834.583
              ],
              [
                600329.68,
                2601716.763
              ]
            ],
            "sheet_code": "S-01-08",
            "row_hint": 1,
            "col_hint": 8
          },
          {
            "id": 42,
            "val": "S09",
            "p": [
              599591.32,
              2601300.74
            ],
            "ring": [
              [
                599559.881,
                2601214.36
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599504.94,
                2601332.18
              ],
              [
                599559.881,
                2601214.36
              ]
            ],
            "sheet_code": "S-02-01",
            "row_hint": 2,
            "col_hint": 1
          },
          {
            "id": 6,
            "val": "S10",
            "p": [
              599709.14,
              2601355.68
            ],
            "ring": [
              [
                599677.701,
                2601269.3
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599622.76,
                2601387.12
              ],
              [
                599677.701,
                2601269.3
              ]
            ],
            "sheet_code": "S-02-02",
            "row_hint": 2,
            "col_hint": 2
          },
          {
            "id": 4,
            "val": "S11",
            "p": [
              599826.96,
              2601410.621
            ],
            "ring": [
              [
                599795.521,
                2601324.241
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599740.58,
                2601442.061
              ],
              [
                599795.521,
                2601324.241
              ]
            ],
            "sheet_code": "S-02-03",
            "row_hint": 2,
            "col_hint": 3
          },
          {
            "id": 15,
            "val": "S12",
            "p": [
              599944.781,
              2601465.561
            ],
            "ring": [
              [
                599913.341,
                2601379.181
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                599858.4,
                2601497.001
              ],
              [
                599913.341,
                2601379.181
              ]
            ],
            "sheet_code": "S-02-04",
            "row_hint": 2,
            "col_hint": 4
          },
          {
            "id": 9,
            "val": "S13",
            "p": [
              600062.6,
              2601520.502
            ],
            "ring": [
              [
                600031.161,
                2601434.121
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                599976.22,
                2601551.941
              ],
              [
                600031.161,
                2601434.121
              ]
            ],
            "sheet_code": "S-02-05",
            "row_hint": 2,
            "col_hint": 5
          },
          {
            "id": 33,
            "val": "S14",
            "p": [
              600180.421,
              2601575.442
            ],
            "ring": [
              [
                600148.981,
                2601489.062
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600094.04,
                2601606.882
              ],
              [
                600148.981,
                2601489.062
              ]
            ],
            "sheet_code": "S-02-06",
            "row_hint": 2,
            "col_hint": 6
          },
          {
            "id": 43,
            "val": "S15",
            "p": [
              600298.24,
              2601630.383
            ],
            "ring": [
              [
                600266.801,
                2601544.002
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600211.86,
                2601661.822
              ],
              [
                600266.801,
                2601544.002
              ]
            ],
            "sheet_code": "S-02-07",
            "row_hint": 2,
            "col_hint": 7
          },
          {
            "id": 44,
            "val": "S16",
            "p": [
              600416.061,
              2601685.323
            ],
            "ring": [
              [
                600384.621,
                2601598.943
              ],
              [
                600502.441,
                2601653.883
              ],
              [
                600447.5,
                2601771.703
              ],
              [
                600329.68,
                2601716.763
              ],
              [
                600384.621,
                2601598.943
              ]
            ],
            "sheet_code": "S-02-08",
            "row_hint": 2,
            "col_hint": 8
          },
          {
            "id": 31,
            "val": "S17",
            "p": [
              599646.261,
              2601182.92
            ],
            "ring": [
              [
                599614.821,
                2601096.54
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599559.881,
                2601214.36
              ],
              [
                599614.821,
                2601096.54
              ]
            ],
            "sheet_code": "S-03-01",
            "row_hint": 3,
            "col_hint": 1
          },
          {
            "id": 45,
            "val": "S18",
            "p": [
              599764.081,
              2601237.86
            ],
            "ring": [
              [
                599732.641,
                2601151.48
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599677.701,
                2601269.3
              ],
              [
                599732.641,
                2601151.48
              ]
            ],
            "sheet_code": "S-03-02",
            "row_hint": 3,
            "col_hint": 2
          },
          {
            "id": 19,
            "val": "S19",
            "p": [
              599881.901,
              2601292.801
            ],
            "ring": [
              [
                599850.461,
                2601206.421
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599795.521,
                2601324.241
              ],
              [
                599850.461,
                2601206.421
              ]
            ],
            "sheet_code": "S-03-03",
            "row_hint": 3,
            "col_hint": 3
          },
          {
            "id": 30,
            "val": "S20",
            "p": [
              599999.721,
              2601347.741
            ],
            "ring": [
              [
                599968.281,
                2601261.361
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                599913.341,
                2601379.181
              ],
              [
                599968.281,
                2601261.361
              ]
            ],
            "sheet_code": "S-03-04",
            "row_hint": 3,
            "col_hint": 4
          },
          {
            "id": 25,
            "val": "S21",
            "p": [
              600117.541,
              2601402.681
            ],
            "ring": [
              [
                600086.101,
                2601316.301
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600031.161,
                2601434.121
              ],
              [
                600086.101,
                2601316.301
              ]
            ],
            "sheet_code": "S-03-05",
            "row_hint": 3,
            "col_hint": 5
          },
          {
            "id": 5,
            "val": "S22",
            "p": [
              600235.361,
              2601457.622
            ],
            "ring": [
              [
                600203.921,
                2601371.242
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600148.981,
                2601489.062
              ],
              [
                600203.921,
                2601371.242
              ]
            ],
            "sheet_code": "S-03-06",
            "row_hint": 3,
            "col_hint": 6
          },
          {
            "id": 26,
            "val": "S23",
            "p": [
              600353.181,
              2601512.562
            ],
            "ring": [
              [
                600321.741,
                2601426.182
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600266.801,
                2601544.002
              ],
              [
                600321.741,
                2601426.182
              ]
            ],
            "sheet_code": "S-03-07",
            "row_hint": 3,
            "col_hint": 7
          },
          {
            "id": 2,
            "val": "S24",
            "p": [
              600471.001,
              2601567.503
            ],
            "ring": [
              [
                600439.561,
                2601481.123
              ],
              [
                600557.381,
                2601536.063
              ],
              [
                600502.441,
                2601653.883
              ],
              [
                600384.621,
                2601598.943
              ],
              [
                600439.561,
                2601481.123
              ]
            ],
            "sheet_code": "S-03-08",
            "row_hint": 3,
            "col_hint": 8
          },
          {
            "id": 3,
            "val": "S25",
            "p": [
              599701.201,
              2601065.1
            ],
            "ring": [
              [
                599669.761,
                2600978.72
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599614.821,
                2601096.54
              ],
              [
                599669.761,
                2600978.72
              ]
            ],
            "sheet_code": "S-04-01",
            "row_hint": 4,
            "col_hint": 1
          },
          {
            "id": 24,
            "val": "S26",
            "p": [
              599819.021,
              2601120.041
            ],
            "ring": [
              [
                599787.582,
                2601033.66
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599732.641,
                2601151.48
              ],
              [
                599787.582,
                2601033.66
              ]
            ],
            "sheet_code": "S-04-02",
            "row_hint": 4,
            "col_hint": 2
          },
          {
            "id": 14,
            "val": "S27",
            "p": [
              599936.841,
              2601174.981
            ],
            "ring": [
              [
                599905.402,
                2601088.601
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                599850.461,
                2601206.421
              ],
              [
                599905.402,
                2601088.601
              ]
            ],
            "sheet_code": "S-04-03",
            "row_hint": 4,
            "col_hint": 3
          },
          {
            "id": 37,
            "val": "S28",
            "p": [
              600054.661,
              2601229.921
            ],
            "ring": [
              [
                600023.222,
                2601143.541
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                599968.281,
                2601261.361
              ],
              [
                600023.222,
                2601143.541
              ]
            ],
            "sheet_code": "S-04-04",
            "row_hint": 4,
            "col_hint": 4
          },
          {
            "id": 17,
            "val": "S29",
            "p": [
              600172.482,
              2601284.861
            ],
            "ring": [
              [
                600141.042,
                2601198.481
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600086.101,
                2601316.301
              ],
              [
                600141.042,
                2601198.481
              ]
            ],
            "sheet_code": "S-04-05",
            "row_hint": 4,
            "col_hint": 5
          },
          {
            "id": 1,
            "val": "S30",
            "p": [
              600290.301,
              2601339.802
            ],
            "ring": [
              [
                600258.862,
                2601253.422
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600203.921,
                2601371.242
              ],
              [
                600258.862,
                2601253.422
              ]
            ],
            "sheet_code": "S-04-06",
            "row_hint": 4,
            "col_hint": 6
          },
          {
            "id": 7,
            "val": "S31",
            "p": [
              600408.122,
              2601394.742
            ],
            "ring": [
              [
                600376.682,
                2601308.362
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600321.741,
                2601426.182
              ],
              [
                600376.682,
                2601308.362
              ]
            ],
            "sheet_code": "S-04-07",
            "row_hint": 4,
            "col_hint": 7
          },
          {
            "id": 20,
            "val": "S32",
            "p": [
              600525.941,
              2601449.683
            ],
            "ring": [
              [
                600494.502,
                2601363.303
              ],
              [
                600612.322,
                2601418.243
              ],
              [
                600557.381,
                2601536.063
              ],
              [
                600439.561,
                2601481.123
              ],
              [
                600494.502,
                2601363.303
              ]
            ],
            "sheet_code": "S-04-08",
            "row_hint": 4,
            "col_hint": 8
          },
          {
            "id": 22,
            "val": "S33",
            "p": [
              599756.142,
              2600947.28
            ],
            "ring": [
              [
                599724.702,
                2600860.9
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599669.761,
                2600978.72
              ],
              [
                599724.702,
                2600860.9
              ]
            ],
            "sheet_code": "S-05-01",
            "row_hint": 5,
            "col_hint": 1
          },
          {
            "id": 16,
            "val": "S34",
            "p": [
              599873.962,
              2601002.22
            ],
            "ring": [
              [
                599842.522,
                2600915.84
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599787.582,
                2601033.66
              ],
              [
                599842.522,
                2600915.84
              ]
            ],
            "sheet_code": "S-05-02",
            "row_hint": 5,
            "col_hint": 2
          },
          {
            "id": 40,
            "val": "S35",
            "p": [
              599991.782,
              2601057.161
            ],
            "ring": [
              [
                599960.342,
                2600970.781
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                599905.402,
                2601088.601
              ],
              [
                599960.342,
                2600970.781
              ]
            ],
            "sheet_code": "S-05-03",
            "row_hint": 5,
            "col_hint": 3
          },
          {
            "id": 11,
            "val": "S36",
            "p": [
              600109.602,
              2601112.101
            ],
            "ring": [
              [
                600078.162,
                2601025.721
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600023.222,
                2601143.541
              ],
              [
                600078.162,
                2601025.721
              ]
            ],
            "sheet_code": "S-05-04",
            "row_hint": 5,
            "col_hint": 4
          },
          {
            "id": 23,
            "val": "S37",
            "p": [
              600227.422,
              2601167.042
            ],
            "ring": [
              [
                600195.982,
                2601080.661
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600141.042,
                2601198.481
              ],
              [
                600195.982,
                2601080.661
              ]
            ],
            "sheet_code": "S-05-05",
            "row_hint": 5,
            "col_hint": 5
          },
          {
            "id": 38,
            "val": "S38",
            "p": [
              600345.242,
              2601221.982
            ],
            "ring": [
              [
                600313.802,
                2601135.602
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600258.862,
                2601253.422
              ],
              [
                600313.802,
                2601135.602
              ]
            ],
            "sheet_code": "S-05-06",
            "row_hint": 5,
            "col_hint": 6
          },
          {
            "id": 34,
            "val": "S39",
            "p": [
              600463.062,
              2601276.923
            ],
            "ring": [
              [
                600431.622,
                2601190.542
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600376.682,
                2601308.362
              ],
              [
                600431.622,
                2601190.542
              ]
            ],
            "sheet_code": "S-05-07",
            "row_hint": 5,
            "col_hint": 7
          },
          {
            "id": 8,
            "val": "S40",
            "p": [
              600580.882,
              2601331.863
            ],
            "ring": [
              [
                600549.442,
                2601245.483
              ],
              [
                600667.262,
                2601300.423
              ],
              [
                600612.322,
                2601418.243
              ],
              [
                600494.502,
                2601363.303
              ],
              [
                600549.442,
                2601245.483
              ]
            ],
            "sheet_code": "S-05-08",
            "row_hint": 5,
            "col_hint": 8
          },
          {
            "id": 48,
            "val": "S41",
            "p": [
              599811.082,
              2600829.46
            ],
            "ring": [
              [
                599779.642,
                2600743.08
              ],
              [
                599897.462,
                2600798.02
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599724.702,
                2600860.9
              ],
              [
                599779.642,
                2600743.08
              ]
            ],
            "sheet_code": "S-06-01",
            "row_hint": 6,
            "col_hint": 1
          },
          {
            "id": 18,
            "val": "S42",
            "p": [
              599928.902,
              2600884.4
            ],
            "ring": [
              [
                599897.462,
                2600798.02
              ],
              [
                600015.282,
                2600852.961
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                599842.522,
                2600915.84
              ],
              [
                599897.462,
                2600798.02
              ]
            ],
            "sheet_code": "S-06-02",
            "row_hint": 6,
            "col_hint": 2
          },
          {
            "id": 32,
            "val": "S43",
            "p": [
              600046.722,
              2600939.341
            ],
            "ring": [
              [
                600015.282,
                2600852.961
              ],
              [
                600133.102,
                2600907.901
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                599960.342,
                2600970.781
              ],
              [
                600015.282,
                2600852.961
              ]
            ],
            "sheet_code": "S-06-03",
            "row_hint": 6,
            "col_hint": 3
          },
          {
            "id": 13,
            "val": "S44",
            "p": [
              600164.542,
              2600994.281
            ],
            "ring": [
              [
                600133.102,
                2600907.901
              ],
              [
                600250.922,
                2600962.841
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600078.162,
                2601025.721
              ],
              [
                600133.102,
                2600907.901
              ]
            ],
            "sheet_code": "S-06-04",
            "row_hint": 6,
            "col_hint": 4
          },
          {
            "id": 28,
            "val": "S45",
            "p": [
              600282.362,
              2601049.221
            ],
            "ring": [
              [
                600250.922,
                2600962.841
              ],
              [
                600368.742,
                2601017.782
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600195.982,
                2601080.661
              ],
              [
                600250.922,
                2600962.841
              ]
            ],
            "sheet_code": "S-06-05",
            "row_hint": 6,
            "col_hint": 5
          },
          {
            "id": 35,
            "val": "S46",
            "p": [
              600400.182,
              2601104.162
            ],
            "ring": [
              [
                600368.742,
                2601017.782
              ],
              [
                600486.562,
                2601072.722
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600313.802,
                2601135.602
              ],
              [
                600368.742,
                2601017.782
              ]
            ],
            "sheet_code": "S-06-06",
            "row_hint": 6,
            "col_hint": 6
          },
          {
            "id": 21,
            "val": "S47",
            "p": [
              600518.002,
              2601159.103
            ],
            "ring": [
              [
                600486.562,
                2601072.722
              ],
              [
                600604.382,
                2601127.663
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600431.622,
                2601190.542
              ],
              [
                600486.562,
                2601072.722
              ]
            ],
            "sheet_code": "S-06-07",
            "row_hint": 6,
            "col_hint": 7
          },
          {
            "id": 27,
            "val": "S48",
            "p": [
              600635.822,
              2601214.043
            ],
            "ring": [
              [
                600604.382,
                2601127.663
              ],
              [
                600722.202,
                2601182.603
              ],
              [
                600667.262,
                2601300.423
              ],
              [
                600549.442,
                2601245.483
              ],
              [
                600604.382,
                2601127.663
              ]
            ],
            "sheet_code": "S-06-08",
            "row_hint": 6,
            "col_hint": 8
          }
        ]
      }
    },
    "survey": {
      "forward": {
        "layer": "survey_points_3d",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"chainage\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    },\n    {\n      \"criterion\": \"offset\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"station\",\n    \"write_value_field\": true,\n    \"value_field\": \"chainage\"\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"survey_points_3d\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named survey_points_3d.\")\n\nif len(project.mapLayersByName(\"road_corridor\")) != 1:\n    raise ValueError(\"Load one road_corridor layer.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"chainage\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    },\n    {\n      \"criterion\": \"offset\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"station\",\n    \"write_value_field\": True,\n    \"value_field\": \"chainage\"\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"survey_points_3d_ordered\")\nproject.addMapLayer(result)\n",
        "path": "",
        "rows": [
          {
            "id": 3,
            "val": 1,
            "p": [
              599372.226,
              2599793.321
            ],
            "station_tag": "STN-01",
            "chainage": 16.865480925799467
          },
          {
            "id": 6,
            "val": 2,
            "p": [
              599402.907,
              2599856.942
            ],
            "station_tag": "STN-02",
            "chainage": 72.83301847562153
          },
          {
            "id": 28,
            "val": 3,
            "p": [
              599481.7,
              2599823.449
            ],
            "station_tag": "STN-03",
            "chainage": 129.01091990644184
          },
          {
            "id": 10,
            "val": 4,
            "p": [
              599494.113,
              2599925.946
            ],
            "station_tag": "STN-04",
            "chainage": 184.2892607878327
          },
          {
            "id": 30,
            "val": 5,
            "p": [
              599589.493,
              2599849.832
            ],
            "station_tag": "STN-05",
            "chainage": 240.1764646475995
          },
          {
            "id": 13,
            "val": 6,
            "p": [
              599608.836,
              2599941.009
            ],
            "station_tag": "STN-06",
            "chainage": 293.709954814458
          },
          {
            "id": 18,
            "val": 7,
            "p": [
              599674.646,
              2599921.046
            ],
            "station_tag": "STN-07",
            "chainage": 348.10693676733774
          },
          {
            "id": 31,
            "val": 8,
            "p": [
              599702.676,
              2600000.363
            ],
            "station_tag": "STN-08",
            "chainage": 401.0273192489438
          },
          {
            "id": 27,
            "val": 9,
            "p": [
              599779.041,
              2599933.536
            ],
            "station_tag": "STN-09",
            "chainage": 454.6393286187338
          },
          {
            "id": 2,
            "val": 10,
            "p": [
              599800.347,
              2600052.451
            ],
            "station_tag": "STN-10",
            "chainage": 505.7824329958674
          },
          {
            "id": 11,
            "val": 11,
            "p": [
              599868.166,
              2599989.937
            ],
            "station_tag": "STN-11",
            "chainage": 556.8059094858583
          },
          {
            "id": 33,
            "val": 12,
            "p": [
              599910.999,
              2600041.121
            ],
            "station_tag": "STN-12",
            "chainage": 607.4154305825823
          },
          {
            "id": 34,
            "val": 13,
            "p": [
              599968.653,
              2599982.759
            ],
            "station_tag": "STN-13",
            "chainage": 658.7721815831112
          },
          {
            "id": 17,
            "val": 14,
            "p": [
              600012.901,
              2600073.025
            ],
            "station_tag": "STN-14",
            "chainage": 708.2606891741932
          },
          {
            "id": 32,
            "val": 15,
            "p": [
              600064.372,
              2599964.881
            ],
            "station_tag": "STN-15",
            "chainage": 759.629354689106
          },
          {
            "id": 19,
            "val": 16,
            "p": [
              600116.001,
              2600039.011
            ],
            "station_tag": "STN-16",
            "chainage": 807.729549744151
          },
          {
            "id": 24,
            "val": 17,
            "p": [
              600161.97,
              2599991.814
            ],
            "station_tag": "STN-17",
            "chainage": 858.5209350721768
          },
          {
            "id": 22,
            "val": 18,
            "p": [
              600221.023,
              2600049.314
            ],
            "station_tag": "STN-18",
            "chainage": 908.6455812880328
          },
          {
            "id": 12,
            "val": 19,
            "p": [
              600255.173,
              2599954.644
            ],
            "station_tag": "STN-19",
            "chainage": 960.2173109875523
          },
          {
            "id": 20,
            "val": 20,
            "p": [
              600329.271,
              2600049.668
            ],
            "station_tag": "STN-20",
            "chainage": 1010.8659837587369
          },
          {
            "id": 9,
            "val": 21,
            "p": [
              600360.68,
              2599962.832
            ],
            "station_tag": "STN-21",
            "chainage": 1062.1616500596617
          },
          {
            "id": 23,
            "val": 22,
            "p": [
              600423.012,
              2599989.221
            ],
            "station_tag": "STN-22",
            "chainage": 1114.2313216378352
          },
          {
            "id": 16,
            "val": 23,
            "p": [
              600452.915,
              2599911.232
            ],
            "station_tag": "STN-23",
            "chainage": 1166.9764340882343
          },
          {
            "id": 26,
            "val": 24,
            "p": [
              600531.358,
              2599976.182
            ],
            "station_tag": "STN-24",
            "chainage": 1219.7022326101342
          },
          {
            "id": 35,
            "val": 25,
            "p": [
              600544.348,
              2599855.614
            ],
            "station_tag": "STN-25",
            "chainage": 1272.7958391902623
          },
          {
            "id": 36,
            "val": 26,
            "p": [
              600620.586,
              2599908.433
            ],
            "station_tag": "STN-26",
            "chainage": 1325.9418201923804
          },
          {
            "id": 4,
            "val": 27,
            "p": [
              600655.586,
              2599849.492
            ],
            "station_tag": "STN-27",
            "chainage": 1379.1459757873704
          },
          {
            "id": 21,
            "val": 28,
            "p": [
              600728.027,
              2599892.043
            ],
            "station_tag": "STN-28",
            "chainage": 1432.5111167321265
          },
          {
            "id": 15,
            "val": 29,
            "p": [
              600748.756,
              2599792.183
            ],
            "station_tag": "STN-29",
            "chainage": 1485.0643153642893
          },
          {
            "id": 5,
            "val": 30,
            "p": [
              600833.886,
              2599878.261
            ],
            "station_tag": "STN-30",
            "chainage": 1538.2287014678402
          },
          {
            "id": 8,
            "val": 31,
            "p": [
              600860.319,
              2599790.048
            ],
            "station_tag": "STN-31",
            "chainage": 1590.6814483811022
          },
          {
            "id": 14,
            "val": 32,
            "p": [
              600922.151,
              2599816.848
            ],
            "station_tag": "STN-32",
            "chainage": 1642.8506549399094
          },
          {
            "id": 1,
            "val": 33,
            "p": [
              600956.191,
              2599741.003
            ],
            "station_tag": "STN-33",
            "chainage": 1693.642359812169
          },
          {
            "id": 25,
            "val": 34,
            "p": [
              601024.49,
              2599815.129
            ],
            "station_tag": "STN-34",
            "chainage": 1745.2965085091182
          },
          {
            "id": 29,
            "val": 35,
            "p": [
              601055.95,
              2599698.978
            ],
            "station_tag": "STN-35",
            "chainage": 1794.6099720815916
          },
          {
            "id": 7,
            "val": 36,
            "p": [
              601116.663,
              2599767.767
            ],
            "station_tag": "STN-36",
            "chainage": 1846.7876726821835
          }
        ]
      },
      "reverse": {
        "layer": "survey_points_3d",
        "spec": "{\n  \"levels\": [\n    {\n      \"criterion\": \"chainage\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      },\n      \"descending\": true\n    },\n    {\n      \"criterion\": \"offset\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"station\",\n    \"write_value_field\": true,\n    \"value_field\": \"chainage\"\n  }\n}",
        "code": "import json\nimport processing\nfrom qgis.core import QgsProject\n\nproject = QgsProject.instance()\ninputs = project.mapLayersByName(\"survey_points_3d\")\nif len(inputs) != 1:\n    raise ValueError(\"Load exactly one layer named survey_points_3d.\")\n\nif len(project.mapLayersByName(\"road_corridor\")) != 1:\n    raise ValueError(\"Load one road_corridor layer.\")\n\nspec = {\n  \"levels\": [\n    {\n      \"criterion\": \"chainage\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      },\n      \"descending\": True\n    },\n    {\n      \"criterion\": \"offset\",\n      \"params\": {\n        \"layer\": \"road_corridor\"\n      }\n    }\n  ],\n  \"numbering\": {\n    \"field\": \"station\",\n    \"write_value_field\": True,\n    \"value_field\": \"chainage\"\n  }\n}\n\nresult = processing.run(\"sort:sortfeatures\", {\n    \"INPUT\": inputs[0],\n    \"SPEC\": json.dumps(spec),\n    \"OUTPUT\": \"memory:\"\n})[\"OUTPUT\"]\nresult.setName(\"survey_points_3d_ordered\")\nproject.addMapLayer(result)\n",
        "path": "",
        "rows": [
          {
            "id": 7,
            "val": 1,
            "p": [
              601116.663,
              2599767.767
            ],
            "station_tag": "STN-36",
            "chainage": 1846.7876726821835
          },
          {
            "id": 29,
            "val": 2,
            "p": [
              601055.95,
              2599698.978
            ],
            "station_tag": "STN-35",
            "chainage": 1794.6099720815916
          },
          {
            "id": 25,
            "val": 3,
            "p": [
              601024.49,
              2599815.129
            ],
            "station_tag": "STN-34",
            "chainage": 1745.2965085091182
          },
          {
            "id": 1,
            "val": 4,
            "p": [
              600956.191,
              2599741.003
            ],
            "station_tag": "STN-33",
            "chainage": 1693.642359812169
          },
          {
            "id": 14,
            "val": 5,
            "p": [
              600922.151,
              2599816.848
            ],
            "station_tag": "STN-32",
            "chainage": 1642.8506549399094
          },
          {
            "id": 8,
            "val": 6,
            "p": [
              600860.319,
              2599790.048
            ],
            "station_tag": "STN-31",
            "chainage": 1590.6814483811022
          },
          {
            "id": 5,
            "val": 7,
            "p": [
              600833.886,
              2599878.261
            ],
            "station_tag": "STN-30",
            "chainage": 1538.2287014678402
          },
          {
            "id": 15,
            "val": 8,
            "p": [
              600748.756,
              2599792.183
            ],
            "station_tag": "STN-29",
            "chainage": 1485.0643153642893
          },
          {
            "id": 21,
            "val": 9,
            "p": [
              600728.027,
              2599892.043
            ],
            "station_tag": "STN-28",
            "chainage": 1432.5111167321265
          },
          {
            "id": 4,
            "val": 10,
            "p": [
              600655.586,
              2599849.492
            ],
            "station_tag": "STN-27",
            "chainage": 1379.1459757873704
          },
          {
            "id": 36,
            "val": 11,
            "p": [
              600620.586,
              2599908.433
            ],
            "station_tag": "STN-26",
            "chainage": 1325.9418201923804
          },
          {
            "id": 35,
            "val": 12,
            "p": [
              600544.348,
              2599855.614
            ],
            "station_tag": "STN-25",
            "chainage": 1272.7958391902623
          },
          {
            "id": 26,
            "val": 13,
            "p": [
              600531.358,
              2599976.182
            ],
            "station_tag": "STN-24",
            "chainage": 1219.7022326101342
          },
          {
            "id": 16,
            "val": 14,
            "p": [
              600452.915,
              2599911.232
            ],
            "station_tag": "STN-23",
            "chainage": 1166.9764340882343
          },
          {
            "id": 23,
            "val": 15,
            "p": [
              600423.012,
              2599989.221
            ],
            "station_tag": "STN-22",
            "chainage": 1114.2313216378352
          },
          {
            "id": 9,
            "val": 16,
            "p": [
              600360.68,
              2599962.832
            ],
            "station_tag": "STN-21",
            "chainage": 1062.1616500596617
          },
          {
            "id": 20,
            "val": 17,
            "p": [
              600329.271,
              2600049.668
            ],
            "station_tag": "STN-20",
            "chainage": 1010.8659837587369
          },
          {
            "id": 12,
            "val": 18,
            "p": [
              600255.173,
              2599954.644
            ],
            "station_tag": "STN-19",
            "chainage": 960.2173109875523
          },
          {
            "id": 22,
            "val": 19,
            "p": [
              600221.023,
              2600049.314
            ],
            "station_tag": "STN-18",
            "chainage": 908.6455812880328
          },
          {
            "id": 24,
            "val": 20,
            "p": [
              600161.97,
              2599991.814
            ],
            "station_tag": "STN-17",
            "chainage": 858.5209350721768
          },
          {
            "id": 19,
            "val": 21,
            "p": [
              600116.001,
              2600039.011
            ],
            "station_tag": "STN-16",
            "chainage": 807.729549744151
          },
          {
            "id": 32,
            "val": 22,
            "p": [
              600064.372,
              2599964.881
            ],
            "station_tag": "STN-15",
            "chainage": 759.629354689106
          },
          {
            "id": 17,
            "val": 23,
            "p": [
              600012.901,
              2600073.025
            ],
            "station_tag": "STN-14",
            "chainage": 708.2606891741932
          },
          {
            "id": 34,
            "val": 24,
            "p": [
              599968.653,
              2599982.759
            ],
            "station_tag": "STN-13",
            "chainage": 658.7721815831112
          },
          {
            "id": 33,
            "val": 25,
            "p": [
              599910.999,
              2600041.121
            ],
            "station_tag": "STN-12",
            "chainage": 607.4154305825823
          },
          {
            "id": 11,
            "val": 26,
            "p": [
              599868.166,
              2599989.937
            ],
            "station_tag": "STN-11",
            "chainage": 556.8059094858583
          },
          {
            "id": 2,
            "val": 27,
            "p": [
              599800.347,
              2600052.451
            ],
            "station_tag": "STN-10",
            "chainage": 505.7824329958674
          },
          {
            "id": 27,
            "val": 28,
            "p": [
              599779.041,
              2599933.536
            ],
            "station_tag": "STN-09",
            "chainage": 454.6393286187338
          },
          {
            "id": 31,
            "val": 29,
            "p": [
              599702.676,
              2600000.363
            ],
            "station_tag": "STN-08",
            "chainage": 401.0273192489438
          },
          {
            "id": 18,
            "val": 30,
            "p": [
              599674.646,
              2599921.046
            ],
            "station_tag": "STN-07",
            "chainage": 348.10693676733774
          },
          {
            "id": 13,
            "val": 31,
            "p": [
              599608.836,
              2599941.009
            ],
            "station_tag": "STN-06",
            "chainage": 293.709954814458
          },
          {
            "id": 30,
            "val": 32,
            "p": [
              599589.493,
              2599849.832
            ],
            "station_tag": "STN-05",
            "chainage": 240.1764646475995
          },
          {
            "id": 10,
            "val": 33,
            "p": [
              599494.113,
              2599925.946
            ],
            "station_tag": "STN-04",
            "chainage": 184.2892607878327
          },
          {
            "id": 28,
            "val": 34,
            "p": [
              599481.7,
              2599823.449
            ],
            "station_tag": "STN-03",
            "chainage": 129.01091990644184
          },
          {
            "id": 6,
            "val": 35,
            "p": [
              599402.907,
              2599856.942
            ],
            "station_tag": "STN-02",
            "chainage": 72.83301847562153
          },
          {
            "id": 3,
            "val": 36,
            "p": [
              599372.226,
              2599793.321
            ],
            "station_tag": "STN-01",
            "chainage": 16.865480925799467
          }
        ]
      }
    }
  },
  "road": [
    [
      599350,
      2599800,
      56.57
    ],
    [
      599450,
      2599850.213,
      59.83
    ],
    [
      599550,
      2599897.838,
      63.21
    ],
    [
      599650,
      2599940.444,
      66.71
    ],
    [
      599750,
      2599975.893,
      70.32
    ],
    [
      599850,
      2600002.478,
      74.04
    ],
    [
      599950,
      2600019.014,
      77.86
    ],
    [
      600050,
      2600024.915,
      81.78
    ],
    [
      600150,
      2600020.226,
      85.77
    ],
    [
      600250,
      2600005.623,
      89.84
    ],
    [
      600350,
      2599982.368,
      93.94
    ],
    [
      600450,
      2599952.24,
      98.06
    ],
    [
      600550,
      2599917.424,
      102.14
    ],
    [
      600650,
      2599880.385,
      106.17
    ],
    [
      600750,
      2599843.719,
      110.1
    ],
    [
      600850,
      2599810,
      113.91
    ],
    [
      600950,
      2599781.628,
      117.56
    ],
    [
      601050,
      2599760.685,
      121.04
    ],
    [
      601150,
      2599748.81,
      124.33
    ]
  ],
  "cshape": [
    [
      76.0909090909091,
      70,
      false
    ],
    [
      27,
      70,
      true
    ],
    [
      27.6470947265625,
      27.6470947265625,
      true
    ]
  ]
};
const orders = [
  [
    "Reading",
    [
      [
        58.5,
        27.5
      ],
      [
        136.83,
        27.5
      ],
      [
        215.17,
        27.5
      ],
      [
        293.5,
        27.5
      ],
      [
        58.5,
        105.83
      ],
      [
        136.83,
        105.83
      ],
      [
        215.17,
        105.83
      ],
      [
        293.5,
        105.83
      ],
      [
        58.5,
        184.17
      ],
      [
        136.83,
        184.17
      ],
      [
        215.17,
        184.17
      ],
      [
        293.5,
        184.17
      ],
      [
        58.5,
        262.5
      ],
      [
        136.83,
        262.5
      ],
      [
        215.17,
        262.5
      ],
      [
        293.5,
        262.5
      ]
    ],
    "Each row starts on the left. After 04, the sequence returns to the first column."
  ],
  [
    "Zigzag",
    [
      [
        58.5,
        27.5
      ],
      [
        136.83,
        27.5
      ],
      [
        215.17,
        27.5
      ],
      [
        293.5,
        27.5
      ],
      [
        293.5,
        105.83
      ],
      [
        215.17,
        105.83
      ],
      [
        136.83,
        105.83
      ],
      [
        58.5,
        105.83
      ],
      [
        58.5,
        184.17
      ],
      [
        136.83,
        184.17
      ],
      [
        215.17,
        184.17
      ],
      [
        293.5,
        184.17
      ],
      [
        293.5,
        262.5
      ],
      [
        215.17,
        262.5
      ],
      [
        136.83,
        262.5
      ],
      [
        58.5,
        262.5
      ]
    ],
    "Alternating direction keeps 04 and 05 in the same column."
  ],
  [
    "Tilted 25°",
    [
      [
        58.5,
        102.23
      ],
      [
        111.92,
        77.32
      ],
      [
        165.34,
        52.41
      ],
      [
        218.77,
        27.5
      ],
      [
        243.68,
        80.92
      ],
      [
        190.26,
        105.83
      ],
      [
        136.83,
        130.74
      ],
      [
        83.41,
        155.66
      ],
      [
        108.32,
        209.08
      ],
      [
        161.74,
        184.17
      ],
      [
        215.17,
        159.26
      ],
      [
        268.59,
        134.34
      ],
      [
        293.5,
        187.77
      ],
      [
        240.08,
        212.68
      ],
      [
        186.66,
        237.59
      ],
      [
        133.23,
        262.5
      ]
    ],
    "The grid is tilted 25° counter-clockwise. SORT follows its rows in alternating directions."
  ],
  [
    "Hilbert",
    [
      [
        58.5,
        262.5
      ],
      [
        136.83,
        262.5
      ],
      [
        136.83,
        184.17
      ],
      [
        58.5,
        184.17
      ],
      [
        58.5,
        105.83
      ],
      [
        58.5,
        27.5
      ],
      [
        136.83,
        27.5
      ],
      [
        136.83,
        105.83
      ],
      [
        215.17,
        105.83
      ],
      [
        215.17,
        27.5
      ],
      [
        293.5,
        27.5
      ],
      [
        293.5,
        105.83
      ],
      [
        293.5,
        184.17
      ],
      [
        215.17,
        184.17
      ],
      [
        215.17,
        262.5
      ],
      [
        293.5,
        262.5
      ]
    ],
    "On this complete 4 × 4 grid, every step moves to a cell with a shared edge."
  ],
  [
    "Morton",
    [
      [
        58.5,
        262.5
      ],
      [
        136.83,
        262.5
      ],
      [
        58.5,
        184.17
      ],
      [
        136.83,
        184.17
      ],
      [
        215.17,
        262.5
      ],
      [
        293.5,
        262.5
      ],
      [
        215.17,
        184.17
      ],
      [
        293.5,
        184.17
      ],
      [
        58.5,
        105.83
      ],
      [
        136.83,
        105.83
      ],
      [
        58.5,
        27.5
      ],
      [
        136.83,
        27.5
      ],
      [
        215.17,
        105.83
      ],
      [
        293.5,
        105.83
      ],
      [
        215.17,
        27.5
      ],
      [
        293.5,
        27.5
      ]
    ],
    "The sequence follows Z-shaped groups. Watch the longer return from 08 to 09."
  ],
  [
    "Nearest",
    [
      [
        58.5,
        31.06
      ],
      [
        108.35,
        73.79
      ],
      [
        158.2,
        45.3
      ],
      [
        200.92,
        91.59
      ],
      [
        143.95,
        141.44
      ],
      [
        65.62,
        123.64
      ],
      [
        111.91,
        194.85
      ],
      [
        69.18,
        226.89
      ],
      [
        126.15,
        258.94
      ],
      [
        176,
        219.77
      ],
      [
        215.17,
        166.36
      ],
      [
        243.65,
        251.82
      ],
      [
        293.5,
        205.53
      ],
      [
        286.38,
        137.88
      ],
      [
        279.26,
        88.03
      ],
      [
        247.21,
        31.06
      ]
    ],
    "Start near the top left, visit nearby points and improve with 2-opt. Distances are straight lines."
  ],
  [
    "Clockwise",
    [
      [
        176,
        27.5
      ],
      [
        220.97,
        36.44
      ],
      [
        259.09,
        61.91
      ],
      [
        284.56,
        100.03
      ],
      [
        293.5,
        145
      ],
      [
        284.56,
        189.97
      ],
      [
        259.09,
        228.09
      ],
      [
        220.97,
        253.56
      ],
      [
        176,
        262.5
      ],
      [
        131.03,
        253.56
      ],
      [
        92.91,
        228.09
      ],
      [
        67.44,
        189.97
      ],
      [
        58.5,
        145
      ],
      [
        67.44,
        100.03
      ],
      [
        92.91,
        61.91
      ],
      [
        131.03,
        36.44
      ]
    ],
    "Start at north and increase the angle clockwise around the centre."
  ]
];

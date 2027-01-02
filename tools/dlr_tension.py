"""DLR-FB 2019-23, Fig. 4.7. Rebuild six experimental traces in PDF plotting order."""

from __future__ import annotations

import argparse
from decimal import Context, Decimal, localcontext
from hashlib import sha256
from pathlib import Path

from opensolids.observations._builder import ObservationRows
from opensolids.observations._storage import IntegrityError, canonical

PACK = (
    Path(__file__).resolve().parents[1]
    / "src/opensolids/observations/_dlr_tension/dlr_tension.json"
)
SID = "dlr19-dic"
URL = "https://elib.dlr.de/131273/1/DLR-FB-2019-23_GordanThiede.pdf"
SHA = "d104d73c229aeddbd0cfa07f746365c9e4bf4c497774e2343cea81d4cee3d372"
_TERMS = "Selected numerical readings with attribution. No license to redistribute the original DLR report is asserted."
_LOC = "p. 58, Fig. 4.7"
_NOTE = (
    "Approximate experimental markers. True stress vs mechanical strain under tensile loading. "
    "Isothermal DIC and true conversion, §4.2 and Thiede et al. (2018), DOI 10.2322/tastj.16.345, §3.2. "
    "PDF drawing order is not a time series. Strain noise, near-origin omissions and non-monotonic readings preclude direct use as hardening data."
)
# One row = PDF drawing index, strain in millionths, true stress in tenths of MPa.
# Omit centers within one marker half-width of zero strain or left of it
# (strain <= 0.00025). Never substitute a fitted curve or origin.
_MARKS = {
    (800, 0): """
53 255 284
54 299 392
55 395 465
56 454 545
57 508 635
58 616 718
59 686 809
60 896 887
61 987 971
62 917 1066
63 1046 1129
64 1197 1216
65 1197 1285
66 1267 1371
67 1326 1476
68 1423 1535
69 1536 1611
70 1627 1685
71 1756 1767
72 1853 1866
73 1912 1906
74 2025 2013
75 2224 2096
76 2343 2149
77 2574 2215
78 2983 2303
79 3289 2331
80 3591 2392
81 4155 2410
82 4903 2426
83 5662 2438
84 6275 2445
85 6861 2461
86 7577 2497
87 8330 2486
88 9024 2497
89 9653 2499
90 10336 2508
91 10976 2516
92 11530 2516
93 12192 2520
94 12913 2517
95 13564 2529
96 14258 2545
97 14850 2548
98 15409 2557
99 15990 2559
100 16609 2565
101 17711 2574
""",
    (800, 10): """
117 417 512
118 460 579
119 573 701
120 675 772
121 799 866
122 820 982
123 933 1043
124 1068 1130
125 1132 1173
126 1278 1282
127 1299 1329
128 1476 1447
129 1563 1516
130 1713 1608
131 1853 1655
132 2052 1722
133 2364 1805
134 2612 1844
135 2918 1890
136 3537 1937
137 3999 1942
138 4451 1962
139 5086 1984
140 5635 1966
141 6243 1998
142 6866 2023
143 7475 1992
144 7878 2025
145 8373 2008
146 9029 2033
147 9454 2007
148 10100 2024
149 10498 2037
150 11025 2020
151 11676 2040
152 12203 2044
153 12633 2047
154 13160 2060
155 13655 2050
156 14182 2062
157 14785 2038
158 15237 2083
159 15802 2064
160 16367 2062
161 16867 2071
162 17329 2062
163 17835 2035
164 18357 2052
""",
    (800, 20): """
185 250 284
186 309 335
187 374 393
188 358 445
189 368 493
190 433 539
191 497 604
192 540 624
193 610 685
194 669 748
195 718 774
196 804 858
197 852 887
198 955 934
199 965 996
200 992 1041
201 1079 1075
202 1062 1138
203 1170 1170
204 1164 1234
205 1116 1296
206 1616 1346
207 1401 1374
208 1498 1434
209 1546 1489
210 1380 1549
211 1649 1568
212 1950 1618
213 1987 1624
214 1858 1626
215 2213 1689
216 2482 1720
217 2676 1754
218 2999 1782
219 2762 1784
220 3574 1841
221 3795 1835
222 4134 1820
223 4510 1823
224 4849 1830
225 5323 1862
226 5651 1847
227 5839 1852
228 6345 1867
229 6539 1862
230 6840 1867
231 7189 1867
232 7523 1873
233 7722 1861
234 7964 1858
235 8362 1871
236 8669 1873
237 8991 1888
238 9271 1876
239 9540 1889
240 9847 1886
241 10132 1869
242 10401 1884
243 10939 1903
244 11057 1893
245 11262 1879
246 11681 1883
247 11956 1878
248 12321 1894
249 12703 1892
250 12918 1892
251 13171 1904
252 13564 1887
253 13833 1873
254 14091 1894
255 14478 1904
256 14790 1905
257 15000 1888
258 15231 1904
259 15780 1888
260 15839 1892
261 16103 1886
262 16592 1893
263 16786 1886
264 17130 1891
265 17496 1891
266 17711 1889
""",
    (1000, 0): """
350 288 279
351 347 330
352 417 393
353 567 446
354 756 517
355 874 575
356 998 661
357 1197 718
358 1347 757
359 1487 817
360 1756 856
361 2106 905
362 2563 933
363 3079 954
364 3790 946
365 4478 955
366 5134 959
367 5957 949
368 6786 961
369 7566 952
370 8384 943
371 9137 953
372 9857 941
373 10767 930
374 11552 929
375 12300 933
376 13198 933
377 13903 926
378 14602 942
379 15468 915
380 16264 932
381 17034 904
382 17856 924
""",
    (1000, 10): """
384 949 504
385 966 555
386 1030 587
387 1191 610
388 1380 642
389 1181 658
390 1466 689
391 1627 710
392 1896 741
393 1934 787
394 2170 783
395 2509 799
396 2504 797
397 3020 809
398 3085 818
399 3268 826
400 3542 807
401 3870 820
402 3946 813
403 4274 820
404 4553 801
405 4580 813
406 4973 799
407 5081 789
408 5333 779
409 5527 811
410 5748 783
411 6022 791
412 6291 793
413 6399 773
414 6603 787
415 6668 780
416 7012 782
417 7146 771
418 7318 787
419 7700 778
420 7813 779
421 7910 764
422 8136 762
423 8459 775
424 8513 782
425 8776 779
426 8905 746
427 8964 754
428 9293 763
429 9664 762
430 9761 751
431 9960 749
432 10207 759
433 10342 761
434 10546 738
435 10643 750
436 10793 764
437 11084 740
438 11213 739
439 11321 758
440 11622 744
441 11875 731
442 12122 760
443 12251 759
444 12499 728
445 12762 732
446 12924 736
447 12972 749
448 13139 748
449 13273 739
450 13456 747
451 13575 739
452 13822 730
453 14005 745
454 14086 732
455 14139 736
456 14451 721
457 14532 722
458 14914 722
459 15420 719
460 15624 724
461 15613 728
462 15732 732
463 15802 716
464 15915 732
465 16124 717
466 16356 729
467 16415 722
468 16544 710
469 16807 706
470 17001 716
471 17066 721
472 17313 707
473 17523 719
474 17518 690
475 17846 713
""",
    (1000, 20): """
489 277 170
490 288 183
492 261 203
496 261 235
497 471 252
500 309 302
501 282 312
502 358 305
503 315 338
504 374 345
505 471 362
506 315 370
507 514 389
508 643 400
509 460 392
510 605 424
511 632 437
512 621 445
513 659 467
514 782 468
515 793 457
516 809 475
517 890 509
518 589 514
519 745 529
520 476 527
521 976 547
522 858 570
523 1062 556
524 982 563
525 1036 574
526 1014 596
527 1079 607
528 1105 616
529 1197 620
530 1197 650
531 1240 666
532 1294 657
533 1514 687
534 1439 668
535 1756 680
536 1590 692
537 1643 695
538 1826 713
539 1390 703
540 1788 709
541 1837 715
542 1751 727
543 1778 726
544 2106 725
545 1993 724
546 2133 732
547 2127 740
548 2068 730
549 2316 759
550 2235 744
551 2386 765
552 2445 752
553 2321 763
554 2563 758
555 2768 780
556 2708 765
557 2907 769
558 3015 781
559 2956 763
560 2961 767
561 3144 762
562 3236 746
563 3391 756
564 3359 766
565 3483 748
566 3671 768
567 3741 766
568 3698 734
569 3730 778
570 3655 756
571 3747 752
572 3779 759
573 4290 755
574 4080 752
575 4430 754
576 4424 737
577 4510 751
578 4661 745
579 4484 749
580 4640 747
581 4742 737
582 4704 754
583 4822 734
584 4812 761
585 5866 728
586 6807 723
587 7641 710
588 8620 709
589 9303 690
590 10191 692
591 10917 675
592 11514 682
593 12278 684
594 12488 668
595 13526 666
596 13827 669
597 14613 661
598 15301 655
599 15694 648
600 16302 652
601 16791 662
602 17275 642
603 17867 644
""",
}


def _source(b):
    b.tables["sources"].append(
        {
            "source_id": SID,
            "title": "Validation of Damage Parameter Based Finite Element Fatigue Life Analysis Results to Combustion Chamber Type Thermomechanical Fatigue Panel Tests",
            "year": "2019",
            "publisher": "DLR",
            "doi": "",
            "url": URL,
            "accessed": "2027-01-01",
            "rights": _TERMS,
            "rights_url": "https://elib.dlr.de/131273/",
            "sha256": SHA,
            "notes": "DLR-FB 2019-23, pp. 55–58, Fig. 4.7. Experimental markers, excluding near-zero strain. See also DOI 10.2322/tastj.16.345 for the DIC method.",
            "track": b.track,
        }
    )
    b.credits[SID] = {
        "authors": "R. G. Thiede",
        "doi": "",
        "license": _TERMS,
        "version": "DLR-FB 2019-23",
        "license_url": "https://elib.dlr.de/131273/",
        "changes": "Selected experimental marker readings in SI, split by exposure and temperature. No artwork supplied.",
    }


def build():
    with localcontext(Context(prec=40)):
        b = ObservationRows("DLR tensile tests", {"MPa": ("Pa", Decimal("1e6"))}, {})
        _source(b)
        for (temp, hours), raw in _MARKS.items():
            condition = f"dlr19-cucrzr-{temp}k-{hours}h"
            panel = "a" if temp == 800 else "b"
            state = (
                f"Cold-worked Elbrodur N, {hours} h prior exposure at {temp} K"
                if hours
                else f"Cold-worked Elbrodur N, {temp} K test, no prior ageing hold"
            )
            b.condition(
                condition,
                "CuCrZr",
                "rolled",
                state,
                "hourglass coupon, 5.64 mm minimum diameter",
                "KME plate, Schenck PC63M, displacement control and ARAMIS optical measurement. One plotted series. Individual bar IDs, strain rate and replicate counts unreported.",
            )
            for line in raw.strip().splitlines():
                index, x, y = line.split()
                b.add(
                    SID,
                    condition,
                    "stress_true",
                    str(Decimal(y) / 10),
                    "MPa",
                    locator=f"{_LOC}{panel}, {hours}h_exp, vector path {index}",
                    method="tensile_dic",
                    basis="digitized",
                    statistic="chart marker",
                    temp=str(temp),
                    temp_unit="K",
                    specimen=f"Fig.4.7{panel}-{hours}h-exp",
                    history={
                        "mechanical_strain": str(Decimal(x) / 1_000_000),
                        "exposure_h": hours,
                        "path": int(index),
                        "marker": {0: "square", 10: "circle", 20: "triangle"}[hours],
                        "strain_reading_allowance": 0.00025,
                        "stress_reading_allowance_MPa": 5 if temp == 800 else 2,
                        "specimen_id_basis": "series label, not an individual coupon identifier",
                    },
                    notes=_NOTE,
                    flags=("approximate coordinates", "plot order only"),
                    steps=(
                        "Read outlined marker centers in Fig. 4.7. Use centroid for triangles. Retain strain >0.00025. Half-symbol allowances are extraction scales only.",
                        "Convert MPa to Pa. Retain dimensionless mechanical strain.",
                    ),
                )
        return canonical(b.result())


if __name__ == "__main__":
    from opensolids.observations._dlr_tension import DLR_TENSION_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = build()
    if sha256(raw).hexdigest() != DLR_TENSION_SHA256:
        raise IntegrityError("Review the DLR tension traces")
    if args.write:
        PACK.write_bytes(raw)
    if raw != PACK.read_bytes():
        raise IntegrityError("Rebuild dlr_tension.json")
    print(f"Verified {PACK.name} ({len(raw):,} bytes)")

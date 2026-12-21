# ECO346 Assignment 4: Food Insecurity Across Pakistan's Districts

Abdul Haseeb, FA24-BED-001. Python. Focus district: Abbottabad (k = 1).

Run `python code/a4.py` (needs pandas, geopandas, pyogrio, mapclassify, matplotlib). Data is read from the course repository.

## Q1. District shares and the join
- 126 districts; 126 of 133 map units receive a value.
- 7 districts have fewer than 50 households.

## Q2. Two classifications
![](figures/q2_quantile_vs_fisherjenks.svg)

| Scheme | Breaks (%) |
|---|---|
| Quantile | 0.7, 6.4, 9.7, 14.3, 21.1, 58.8 |
| Fisher-Jenks | 0.7, 7.5, 14.8, 23.0, 32.0, 58.8 |

Quantile breaks put about 25 districts in every colour, so anything above 21.1% looks equally severe. Fisher-Jenks groups similar values, leaving only 5 districts in the darkest class. The data are skewed, with a few very high shares, so the two rules cut them very differently. I would publish Fisher-Jenks, because its darkest colour picks out the districts where food insecurity really is severe.

## Q3. Province against district
![](figures/q3_province_vs_district.svg)

| Province | Food insecure (%) |
|---|---|
| Khyber Pakhtunkhwa | 9.0 |
| Punjab (incl. Islamabad) | 12.7 |
| Sindh | 13.8 |
| Balochistan | 20.9 |

The province map hides the large gaps inside each province. Punjab's average is 12.7%, but Layyah is at 41.0% while Gujrat is at 2.0%. Balochistan looks uniformly high at 20.9%, yet Awaran is at 58.8% and Gwadar at only 2.1% (both small samples). Help targeted by province would miss the worst districts.

## Q4. Focus district: Abbottabad
- Share 6.4%, 122 households
- Quantile class 2, Fisher-Jenks class 1

It can be coloured, since 122 households is well above 50, but its class is not certain. The 95% interval is about 2.5% to 10.3%, which crosses the quantile breaks at 6.4% and 9.7%. Its colour even changes between the two schemes. A reader should be told that food insecurity there is low, but small differences from similar districts mean little.

## Q5. Critique and redesign
Three weaknesses of the quantile map:
1. It shows no uncertainty. 108 of 126 districts have a 95% interval that crosses a class break, yet each gets one firm colour.
2. The top class runs from 21.1% to 58.8%, hiding very different situations under one colour.
3. Large, thinly populated districts dominate the eye, while small cities such as Lahore and Karachi's districts are hard to see.

![](figures/q5_redesign_intervals.svg)

The redesign fixes the first weakness. Every district is ranked with its 95% interval and household count. It shows that the highest and lowest districts differ clearly, but most intervals in the middle overlap, so their ranks and colours are unreliable. It also shows how far Awaran sits from others in the same top class. What it gives up is geography: a reader can no longer see that high shares cluster in particular regions or which districts are neighbours. It is also longer and slower to read than a map.

*Intervals allow for households being clustered within sampling units (PSUs).*

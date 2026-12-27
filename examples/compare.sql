-- Run against the generated database. Control for both distance and checker count.
select layout, remaining, pips, round(mean_turns, 4) as mean,
       p90, round(bo_finish_by(layout, 2), 4) as by_two
from positions
where pips = 12 and remaining = 4
order by mean_turns, layout;

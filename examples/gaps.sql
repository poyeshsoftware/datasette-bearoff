-- Which groups of at least five positions have the widest range of finish times?
select pips, remaining, count(*) as layouts,
       round(max(mean_turns) - min(mean_turns), 4) as range_turns
from positions
group by pips, remaining
having count(*) >= 5
order by range_turns desc, pips, remaining
limit 10;

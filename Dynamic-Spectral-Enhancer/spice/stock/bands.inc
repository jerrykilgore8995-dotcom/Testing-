.include "band1-and-band2-filters.inc"
.include "band3-filter.inc"
.include "band4-filter.inc"
.include "compressor.inc"

.subckt cat22_bands driver mix rail18 rail10 rail91 rail38 rail32 earth
+ b1_in b2_in b3_in b4_in b1_out b2_out b3_out b4_out
+ params: r109=11k r209=11.3k r309=8.87k r409=9.53k
Xfilter1 driver b1_in b1_filtered rail18 earth cat22_band1_filter
Xfilter2 driver b1_filtered b3_filtered b2_in b2_filtered rail18 earth cat22_band2_filter
Xfilter3 driver b3_in b3_filtered rail18 rail10 earth cat22_band3_filter
Xfilter4 driver b4_in b4_filtered rail18 rail10 earth cat22_band4_filter
Q109 rail18 b1_cv_base b1_cv_out BC169C
Xband1 b1_filtered b1_out mix rail18 rail91 rail38 rail32 earth
+ b1_cv_base b1_cv_out cat22_compressor
+ r09_value={r109} trim01={r101} trim02={r102} trim11={r111} trim12={r112} trim17={r117}
Q209 rail18 b2_cv_base b2_cv_out BC169
Xband2 b2_filtered b2_out mix rail18 rail91 rail38 rail32 earth
+ b2_cv_base b2_cv_out cat22_compressor
+ r09_value={r209} trim01={r201} trim02={r202} trim11={r211} trim12={r212} trim17={r217}
Q309 rail18 b3_cv_base b3_cv_out BC169
Xband3 b3_filtered b3_out mix rail18 rail91 rail38 rail32 earth
+ b3_cv_base b3_cv_out cat22_compressor
+ r08_value=47k r09_value={r309} c02_value=10u c06_value=1u c07_value=10u
+ r35_value=270k r36_value=10k r37_value=10k
+ trim01={r301} trim02={r302} trim11={r311} trim12={r312} trim17={r317}
Q409 rail18 b4_cv_base b4_cv_out BC169
Xband4 b4_filtered b4_out mix rail18 rail91 rail38 rail32 earth
+ b4_cv_base b4_cv_out cat22_compressor
+ r08_value=47k r09_value={r409} c02_value=10u c06_value=1u c07_value=10u
+ r35_value=270k r36_value=10k r37_value=10k
+ trim01={r401} trim02={r402} trim11={r411} trim12={r412} trim17={r417}
.ends cat22_bands

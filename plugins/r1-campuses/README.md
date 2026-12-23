# R1 campus Finders (Claude)

One Claude plugin for each of the 187 universities on the 2025 Carnegie R1 roster. Each connects to a fixed campus route on the hosted [R1 University Finder](https://r1-research-finder.johnetordoff.chatgpt.site/). No account or API key is needed.

To search several campuses, install the combined [Finder for R1 Universities](../r1-universities/README.md) instead. Install single-campus plugins only for the universities you use, because every enabled plugin adds tools and skills to a session.

```text
/plugin marketplace add Johnetordoff/osf-open
/plugin install finder-for-r1-cornell@osf-open-plugins
```

These plugins find DataCite records whose creator or contributor has the university's ROR. A match does not establish a campus repository deposit, peer review or full-text access. Send public topics only, and respect any reported cooldown. The names, versions and skills match the packages offered on the hosted site.

To update, download `/campus/NNN/plugin.zip` for keys 001 through 187 into one folder, then run `python3 scripts/r1_campuses.py FOLDER` and `python3 scripts/marketplace.py`.

| Key | University | Location | Plugin |
| --- | --- | --- | --- |
| 001 | American University | Washington, DC | [`r1-affiliation-american-u`](r1-affiliation-american-u/) |
| 002 | Arizona State University Campus Immersion | Tempe, AZ | [`r1-affiliation-arizona-state`](r1-affiliation-arizona-state/) |
| 003 | Auburn University | Auburn, AL | [`r1-affiliation-auburn`](r1-affiliation-auburn/) |
| 004 | Baylor College of Medicine | Houston, TX | [`finder-for-r1-baylor-medicine`](finder-for-r1-baylor-medicine/) |
| 005 | Baylor University | Waco, TX | [`finder-for-r1-baylor-university`](finder-for-r1-baylor-university/) |
| 006 | Binghamton University | Vestal, NY | [`r1-affiliation-binghamton`](r1-affiliation-binghamton/) |
| 007 | Boston College | Chestnut Hill, MA | [`finder-for-r1-boston-college`](finder-for-r1-boston-college/) |
| 008 | Boston University | Boston, MA | [`r1-affiliation-boston-u`](r1-affiliation-boston-u/) |
| 009 | Brandeis University | Waltham, MA | [`r1-affiliation-brandeis`](r1-affiliation-brandeis/) |
| 010 | Brigham Young University | Provo, UT | [`r1-affiliation-byu`](r1-affiliation-byu/) |
| 011 | Brown University | Providence, RI | [`r1-affiliation-brown`](r1-affiliation-brown/) |
| 012 | California Institute of Technology | Pasadena, CA | [`r1-affiliation-caltech`](r1-affiliation-caltech/) |
| 013 | Carnegie Mellon University | Pittsburgh, PA | [`finder-for-r1-carnegie-mellon`](finder-for-r1-carnegie-mellon/) |
| 014 | Case Western Reserve University | Cleveland, OH | [`r1-affiliation-case-western`](r1-affiliation-case-western/) |
| 015 | Clemson University | Clemson, SC | [`r1-affiliation-clemson`](r1-affiliation-clemson/) |
| 016 | Colorado School of Mines | Golden, CO | [`r1-affiliation-colorado-mines`](r1-affiliation-colorado-mines/) |
| 017 | Colorado State University-Fort Collins | Fort Collins, CO | [`r1-affiliation-colorado-state`](r1-affiliation-colorado-state/) |
| 018 | Columbia University in the City of New York | New York, NY | [`r1-affiliation-columbia`](r1-affiliation-columbia/) |
| 019 | Cornell University | Ithaca, NY | [`finder-for-r1-cornell`](finder-for-r1-cornell/) |
| 020 | CUNY Graduate School and University Center | New York, NY | [`r1-affiliation-cuny-gc`](r1-affiliation-cuny-gc/) |
| 021 | Dartmouth College | Hanover, NH | [`r1-affiliation-dartmouth`](r1-affiliation-dartmouth/) |
| 022 | Drexel University | Philadelphia, PA | [`finder-for-r1-drexel`](finder-for-r1-drexel/) |
| 023 | Duke University | Durham, NC | [`r1-affiliation-duke`](r1-affiliation-duke/) |
| 024 | East Carolina University | Greenville, NC | [`finder-for-r1-east-carolina`](finder-for-r1-east-carolina/) |
| 025 | Emory University | Atlanta, GA | [`finder-for-r1-emory`](finder-for-r1-emory/) |
| 026 | Florida Atlantic University | Boca Raton, FL | [`r1-affiliation-fau`](r1-affiliation-fau/) |
| 027 | Florida International University | Miami, FL | [`r1-affiliation-fiu`](r1-affiliation-fiu/) |
| 028 | Florida State University | Tallahassee, FL | [`finder-for-r1-florida-state`](finder-for-r1-florida-state/) |
| 029 | George Mason University | Fairfax, VA | [`r1-affiliation-george-mason`](r1-affiliation-george-mason/) |
| 030 | George Washington University | Washington, DC | [`finder-for-r1-george-washington`](finder-for-r1-george-washington/) |
| 031 | Georgetown University | Washington, DC | [`finder-for-r1-georgetown`](finder-for-r1-georgetown/) |
| 032 | Georgia Institute of Technology-Main Campus | Atlanta, GA | [`r1-affiliation-georgia-tech`](r1-affiliation-georgia-tech/) |
| 033 | Georgia State University | Atlanta, GA | [`r1-affiliation-georgia-state`](r1-affiliation-georgia-state/) |
| 034 | Harvard University | Cambridge, MA | [`r1-affiliation-harvard`](r1-affiliation-harvard/) |
| 035 | Howard University | Washington, DC | [`r1-affiliation-howard`](r1-affiliation-howard/) |
| 036 | Indiana University-Bloomington | Bloomington, IN | [`r1-affiliation-iu-bloomington`](r1-affiliation-iu-bloomington/) |
| 037 | Indiana University-Purdue University-Indianapolis | Indianapolis, IN | [`finder-for-r1-iu-indianapolis`](finder-for-r1-iu-indianapolis/) |
| 038 | Iowa State University | Ames, IA | [`r1-affiliation-iowa-state`](r1-affiliation-iowa-state/) |
| 039 | Johns Hopkins University | Baltimore, MD | [`finder-for-r1-johns-hopkins`](finder-for-r1-johns-hopkins/) |
| 040 | Kansas State University | Manhattan, KS | [`r1-affiliation-kansas-state`](r1-affiliation-kansas-state/) |
| 041 | Kent State University at Kent | Kent, OH | [`finder-for-r1-kent-state`](finder-for-r1-kent-state/) |
| 042 | Lehigh University | Bethlehem, PA | [`finder-for-r1-lehigh`](finder-for-r1-lehigh/) |
| 043 | Louisiana State University and Agricultural & Mechanical College | Baton Rouge, LA | [`r1-affiliation-lsu`](r1-affiliation-lsu/) |
| 044 | Loyola University Chicago | Chicago, IL | [`r1-affiliation-loyola-chicago`](r1-affiliation-loyola-chicago/) |
| 045 | Massachusetts Institute of Technology | Cambridge, MA | [`r1-affiliation-mit`](r1-affiliation-mit/) |
| 046 | Medical University of South Carolina | Charleston, SC | [`r1-affiliation-musc`](r1-affiliation-musc/) |
| 047 | Michigan State University | East Lansing, MI | [`r1-affiliation-michigan-state`](r1-affiliation-michigan-state/) |
| 048 | Michigan Technological University | Houghton, MI | [`r1-affiliation-michigan-tech`](r1-affiliation-michigan-tech/) |
| 049 | Mississippi State University | Mississippi State, MS | [`r1-affiliation-miss-state`](r1-affiliation-miss-state/) |
| 050 | Missouri University of Science and Technology | Rolla, MO | [`finder-for-r1-missouri-s-and-t`](finder-for-r1-missouri-s-and-t/) |
| 051 | Montana State University | Bozeman, MT | [`finder-for-r1-montana-state`](finder-for-r1-montana-state/) |
| 052 | New Jersey Institute of Technology | Newark, NJ | [`r1-affiliation-njit`](r1-affiliation-njit/) |
| 053 | New Mexico State University-Main Campus | Las Cruces, NM | [`r1-affiliation-nmsu`](r1-affiliation-nmsu/) |
| 054 | New York University | New York, NY | [`r1-affiliation-nyu`](r1-affiliation-nyu/) |
| 055 | North Carolina State University at Raleigh | Raleigh, NC | [`finder-for-r1-nc-state`](finder-for-r1-nc-state/) |
| 056 | North Dakota State University-Main Campus | Fargo, ND | [`r1-affiliation-ndsu`](r1-affiliation-ndsu/) |
| 057 | Northeastern University | Boston, MA | [`finder-for-r1-northeastern`](finder-for-r1-northeastern/) |
| 058 | Northern Arizona University | Flagstaff, AZ | [`r1-affiliation-nau`](r1-affiliation-nau/) |
| 059 | Northwestern University | Evanston, IL | [`r1-affiliation-northwestern`](r1-affiliation-northwestern/) |
| 060 | Nova Southeastern University | Fort Lauderdale, FL | [`r1-affiliation-nova-se`](r1-affiliation-nova-se/) |
| 061 | Ohio State University-Main Campus | Columbus, OH | [`finder-for-r1-ohio-state`](finder-for-r1-ohio-state/) |
| 062 | Ohio University-Main Campus | Athens, OH | [`r1-affiliation-ohio-u`](r1-affiliation-ohio-u/) |
| 063 | Oklahoma State University-Main Campus | Stillwater, OK | [`r1-affiliation-oklahoma-state`](r1-affiliation-oklahoma-state/) |
| 064 | Old Dominion University | Norfolk, VA | [`r1-affiliation-old-dominion`](r1-affiliation-old-dominion/) |
| 065 | Oregon State University | Corvallis, OR | [`r1-affiliation-oregon-state`](r1-affiliation-oregon-state/) |
| 066 | Pennsylvania State University-Main Campus | University Park, PA | [`finder-for-r1-penn-state`](finder-for-r1-penn-state/) |
| 067 | Princeton University | Princeton, NJ | [`finder-for-r1-princeton`](finder-for-r1-princeton/) |
| 068 | Purdue University-Main Campus | West Lafayette, IN | [`r1-affiliation-purdue`](r1-affiliation-purdue/) |
| 069 | Rensselaer Polytechnic Institute | Troy, NY | [`r1-affiliation-rpi`](r1-affiliation-rpi/) |
| 070 | Rice University | Houston, TX | [`r1-affiliation-rice`](r1-affiliation-rice/) |
| 071 | Rutgers University-New Brunswick | New Brunswick, NJ | [`finder-for-r1-rutgers`](finder-for-r1-rutgers/) |
| 072 | Saint Louis University | Saint Louis, MO | [`r1-affiliation-saint-louis-u`](r1-affiliation-saint-louis-u/) |
| 073 | San Diego State University | San Diego, CA | [`r1-affiliation-sdsu`](r1-affiliation-sdsu/) |
| 074 | Southern Illinois University-Carbondale | Carbondale, IL | [`r1-affiliation-siu-carbondale`](r1-affiliation-siu-carbondale/) |
| 075 | Southern Methodist University | Dallas, TX | [`r1-affiliation-smu`](r1-affiliation-smu/) |
| 076 | Stanford University | Stanford, CA | [`r1-affiliation-stanford`](r1-affiliation-stanford/) |
| 077 | Stony Brook University | Stony Brook, NY | [`r1-affiliation-stony-brook`](r1-affiliation-stony-brook/) |
| 078 | Syracuse University | Syracuse, NY | [`r1-affiliation-syracuse`](r1-affiliation-syracuse/) |
| 079 | Temple University | Philadelphia, PA | [`r1-affiliation-temple`](r1-affiliation-temple/) |
| 080 | Texas A&M University-College Station | College Station, TX | [`finder-for-r1-texas-a-and-m`](finder-for-r1-texas-a-and-m/) |
| 081 | Texas Tech University | Lubbock, TX | [`finder-for-r1-texas-tech`](finder-for-r1-texas-tech/) |
| 082 | The Catholic University of America | Washington, DC | [`r1-affiliation-catholic-u`](r1-affiliation-catholic-u/) |
| 083 | The University of Alabama | Tuscaloosa, AL | [`r1-affiliation-u-alabama`](r1-affiliation-u-alabama/) |
| 084 | The University of Montana | Missoula, MT | [`r1-affiliation-u-montana`](r1-affiliation-u-montana/) |
| 085 | The University of Tennessee Health Science Center | Memphis, TN | [`r1-affiliation-uthsc`](r1-affiliation-uthsc/) |
| 086 | The University of Tennessee-Knoxville | Knoxville, TN | [`r1-affiliation-ut-knoxville`](r1-affiliation-ut-knoxville/) |
| 087 | The University of Texas at Arlington | Arlington, TX | [`r1-affiliation-ut-arlington`](r1-affiliation-ut-arlington/) |
| 088 | The University of Texas at Austin | Austin, TX | [`r1-affiliation-ut-austin`](r1-affiliation-ut-austin/) |
| 089 | The University of Texas at Dallas | Richardson, TX | [`finder-for-r1-ut-dallas`](finder-for-r1-ut-dallas/) |
| 090 | The University of Texas at El Paso | El Paso, TX | [`r1-affiliation-utep`](r1-affiliation-utep/) |
| 091 | The University of Texas at San Antonio | San Antonio, TX | [`finder-for-r1-ut-san-antonio`](finder-for-r1-ut-san-antonio/) |
| 092 | The University of Texas Health Science Center at Houston | Houston, TX | [`finder-for-r1-uthealth-houston`](finder-for-r1-uthealth-houston/) |
| 093 | The University of Texas Health Science Center at San Antonio | San Antonio, TX | [`finder-for-r1-ut-health-san-antonio`](finder-for-r1-ut-health-san-antonio/) |
| 094 | Tufts University | Medford, MA | [`finder-for-r1-tufts`](finder-for-r1-tufts/) |
| 095 | Tulane University of Louisiana | New Orleans, LA | [`finder-for-r1-tulane`](finder-for-r1-tulane/) |
| 096 | University at Albany | Albany, NY | [`r1-affiliation-ualbany`](r1-affiliation-ualbany/) |
| 097 | University at Buffalo | Buffalo, NY | [`finder-for-r1-university-at-buffalo`](finder-for-r1-university-at-buffalo/) |
| 098 | University of Alabama at Birmingham | Birmingham, AL | [`r1-affiliation-uab`](r1-affiliation-uab/) |
| 099 | University of Arizona | Tucson, AZ | [`r1-affiliation-u-arizona`](r1-affiliation-u-arizona/) |
| 100 | University of Arkansas | Fayetteville, AR | [`r1-affiliation-u-arkansas`](r1-affiliation-u-arkansas/) |
| 101 | University of California-Berkeley | Berkeley, CA | [`finder-for-r1-uc-berkeley`](finder-for-r1-uc-berkeley/) |
| 102 | University of California-Davis | Davis, CA | [`r1-affiliation-uc-davis`](r1-affiliation-uc-davis/) |
| 103 | University of California-Irvine | Irvine, CA | [`r1-affiliation-uc-irvine`](r1-affiliation-uc-irvine/) |
| 104 | University of California-Los Angeles | Los Angeles, CA | [`r1-affiliation-ucla`](r1-affiliation-ucla/) |
| 105 | University of California-Merced | Merced, CA | [`r1-affiliation-uc-merced`](r1-affiliation-uc-merced/) |
| 106 | University of California-Riverside | Riverside, CA | [`r1-affiliation-uc-riverside`](r1-affiliation-uc-riverside/) |
| 107 | University of California-San Diego | La Jolla, CA | [`r1-affiliation-uc-san-diego`](r1-affiliation-uc-san-diego/) |
| 108 | University of California-San Francisco | San Francisco, CA | [`finder-for-r1-uc-san-francisco`](finder-for-r1-uc-san-francisco/) |
| 109 | University of California-Santa Barbara | Santa Barbara, CA | [`finder-for-r1-uc-santa-barbara`](finder-for-r1-uc-santa-barbara/) |
| 110 | University of California-Santa Cruz | Santa Cruz, CA | [`finder-for-r1-uc-santa-cruz`](finder-for-r1-uc-santa-cruz/) |
| 111 | University of Central Florida | Orlando, FL | [`r1-affiliation-ucf`](r1-affiliation-ucf/) |
| 112 | University of Chicago | Chicago, IL | [`r1-affiliation-uchicago`](r1-affiliation-uchicago/) |
| 113 | University of Cincinnati-Main Campus | Cincinnati, OH | [`r1-affiliation-u-cincinnati`](r1-affiliation-u-cincinnati/) |
| 114 | University of Colorado Boulder | Boulder, CO | [`r1-affiliation-cu-boulder`](r1-affiliation-cu-boulder/) |
| 115 | University of Colorado Denver/Anschutz Medical Campus | Denver, CO | [`r1-affiliation-cu-denver-amc`](r1-affiliation-cu-denver-amc/) |
| 116 | University of Connecticut | Storrs, CT | [`r1-affiliation-uconn`](r1-affiliation-uconn/) |
| 117 | University of Dayton | Dayton, OH | [`r1-affiliation-u-dayton`](r1-affiliation-u-dayton/) |
| 118 | University of Delaware | Newark, DE | [`r1-affiliation-u-delaware`](r1-affiliation-u-delaware/) |
| 119 | University of Denver | Denver, CO | [`r1-affiliation-u-denver`](r1-affiliation-u-denver/) |
| 120 | University of Florida | Gainesville, FL | [`finder-for-r1-u-florida`](finder-for-r1-u-florida/) |
| 121 | University of Georgia | Athens, GA | [`finder-for-r1-u-georgia`](finder-for-r1-u-georgia/) |
| 122 | University of Hawaii at Manoa | Honolulu, HI | [`r1-affiliation-uh-manoa`](r1-affiliation-uh-manoa/) |
| 123 | University of Houston | Houston, TX | [`finder-for-r1-u-houston`](finder-for-r1-u-houston/) |
| 124 | University of Idaho | Moscow, ID | [`r1-affiliation-u-idaho`](r1-affiliation-u-idaho/) |
| 125 | University of Illinois Chicago | Chicago, IL | [`r1-affiliation-uic`](r1-affiliation-uic/) |
| 126 | University of Illinois Urbana-Champaign | Champaign, IL | [`r1-affiliation-uiuc`](r1-affiliation-uiuc/) |
| 127 | University of Iowa | Iowa City, IA | [`r1-affiliation-u-iowa`](r1-affiliation-u-iowa/) |
| 128 | University of Kansas | Lawrence, KS | [`r1-affiliation-u-kansas`](r1-affiliation-u-kansas/) |
| 129 | University of Kentucky | Lexington, KY | [`r1-affiliation-u-kentucky`](r1-affiliation-u-kentucky/) |
| 130 | University of Louisiana at Lafayette | Lafayette, LA | [`r1-affiliation-ul-lafayette`](r1-affiliation-ul-lafayette/) |
| 131 | University of Louisville | Louisville, KY | [`r1-affiliation-u-louisville`](r1-affiliation-u-louisville/) |
| 132 | University of Maine | Orono, ME | [`finder-for-r1-u-maine`](finder-for-r1-u-maine/) |
| 133 | University of Maryland-Baltimore County | Baltimore, MD | [`finder-for-r1-umbc`](finder-for-r1-umbc/) |
| 134 | University of Maryland-College Park | College Park, MD | [`r1-affiliation-umd`](r1-affiliation-umd/) |
| 135 | University of Maryland, Baltimore | Baltimore, MD | [`r1-affiliation-umb`](r1-affiliation-umb/) |
| 136 | University of Massachusetts-Amherst | Amherst, MA | [`r1-affiliation-umass-amherst`](r1-affiliation-umass-amherst/) |
| 137 | University of Massachusetts-Boston | Boston, MA | [`r1-affiliation-umass-boston`](r1-affiliation-umass-boston/) |
| 138 | University of Massachusetts-Lowell | Lowell, MA | [`finder-for-r1-umass-lowell`](finder-for-r1-umass-lowell/) |
| 139 | University of Memphis | Memphis, TN | [`r1-affiliation-u-memphis`](r1-affiliation-u-memphis/) |
| 140 | University of Miami | Coral Gables, FL | [`r1-affiliation-u-miami`](r1-affiliation-u-miami/) |
| 141 | University of Michigan-Ann Arbor | Ann Arbor, MI | [`finder-for-r1-u-michigan`](finder-for-r1-u-michigan/) |
| 142 | University of Minnesota-Twin Cities | Minneapolis, MN | [`finder-for-r1-u-minnesota`](finder-for-r1-u-minnesota/) |
| 143 | University of Mississippi | University, MS | [`r1-affiliation-ole-miss`](r1-affiliation-ole-miss/) |
| 144 | University of Missouri-Columbia | Columbia, MO | [`finder-for-r1-mizzou`](finder-for-r1-mizzou/) |
| 145 | University of Missouri-Kansas City | Kansas City, MO | [`finder-for-r1-umkc`](finder-for-r1-umkc/) |
| 146 | University of Nebraska Medical Center | Omaha, NE | [`finder-for-r1-unmc`](finder-for-r1-unmc/) |
| 147 | University of Nebraska-Lincoln | Lincoln, NE | [`r1-affiliation-unl`](r1-affiliation-unl/) |
| 148 | University of Nevada-Las Vegas | Las Vegas, NV | [`r1-affiliation-unlv`](r1-affiliation-unlv/) |
| 149 | University of Nevada-Reno | Reno, NV | [`r1-affiliation-unr`](r1-affiliation-unr/) |
| 150 | University of New Hampshire-Main Campus | Durham, NH | [`r1-affiliation-unh`](r1-affiliation-unh/) |
| 151 | University of New Mexico-Main Campus | Albuquerque, NM | [`r1-affiliation-unm`](r1-affiliation-unm/) |
| 152 | University of North Carolina at Chapel Hill | Chapel Hill, NC | [`r1-affiliation-unc-chapel-hill`](r1-affiliation-unc-chapel-hill/) |
| 153 | University of North Carolina at Charlotte | Charlotte, NC | [`r1-affiliation-unc-charlotte`](r1-affiliation-unc-charlotte/) |
| 154 | University of North Dakota | Grand Forks, ND | [`finder-for-r1-u-north-dakota`](finder-for-r1-u-north-dakota/) |
| 155 | University of North Texas | Denton, TX | [`r1-affiliation-unt`](r1-affiliation-unt/) |
| 156 | University of Notre Dame | Notre Dame, IN | [`r1-affiliation-notre-dame`](r1-affiliation-notre-dame/) |
| 157 | University of Oklahoma-Norman Campus | Norman, OK | [`finder-for-r1-u-oklahoma`](finder-for-r1-u-oklahoma/) |
| 158 | University of Oregon | Eugene, OR | [`r1-affiliation-u-oregon`](r1-affiliation-u-oregon/) |
| 159 | University of Pennsylvania | Philadelphia, PA | [`finder-for-r1-upenn`](finder-for-r1-upenn/) |
| 160 | University of Pittsburgh-Pittsburgh Campus | Pittsburgh, PA | [`r1-affiliation-pitt`](r1-affiliation-pitt/) |
| 161 | University of Rhode Island | Kingston, RI | [`finder-for-r1-u-rhode-island`](finder-for-r1-u-rhode-island/) |
| 162 | University of Rochester | Rochester, NY | [`r1-affiliation-u-rochester`](r1-affiliation-u-rochester/) |
| 163 | University of South Carolina-Columbia | Columbia, SC | [`r1-affiliation-uofsc`](r1-affiliation-uofsc/) |
| 164 | University of South Florida | Tampa, FL | [`finder-for-r1-u-south-florida`](finder-for-r1-u-south-florida/) |
| 165 | University of Southern California | Los Angeles, CA | [`r1-affiliation-usc`](r1-affiliation-usc/) |
| 166 | University of Southern Mississippi | Hattiesburg, MS | [`r1-affiliation-southern-miss`](r1-affiliation-southern-miss/) |
| 167 | University of Texas Southwestern Medical Center | Dallas, TX | [`finder-for-r1-ut-southwestern`](finder-for-r1-ut-southwestern/) |
| 168 | University of Toledo | Toledo, OH | [`r1-affiliation-u-toledo`](r1-affiliation-u-toledo/) |
| 169 | University of Utah | Salt Lake City, UT | [`r1-affiliation-u-utah`](r1-affiliation-u-utah/) |
| 170 | University of Vermont | Burlington, VT | [`r1-affiliation-u-vermont`](r1-affiliation-u-vermont/) |
| 171 | University of Virginia-Main Campus | Charlottesville, VA | [`finder-for-r1-u-virginia`](finder-for-r1-u-virginia/) |
| 172 | University of Washington-Seattle Campus | Seattle, WA | [`r1-affiliation-uw-seattle`](r1-affiliation-uw-seattle/) |
| 173 | University of Wisconsin-Madison | Madison, WI | [`r1-affiliation-uw-madison`](r1-affiliation-uw-madison/) |
| 174 | University of Wisconsin-Milwaukee | Milwaukee, WI | [`r1-affiliation-uw-milwaukee`](r1-affiliation-uw-milwaukee/) |
| 175 | University of Wyoming | Laramie, WY | [`r1-affiliation-u-wyoming`](r1-affiliation-u-wyoming/) |
| 176 | Utah State University | Logan, UT | [`r1-affiliation-utah-state`](r1-affiliation-utah-state/) |
| 177 | Vanderbilt University | Nashville, TN | [`r1-affiliation-vanderbilt`](r1-affiliation-vanderbilt/) |
| 178 | Virginia Commonwealth University | Richmond, VA | [`r1-affiliation-vcu`](r1-affiliation-vcu/) |
| 179 | Virginia Polytechnic Institute and State University | Blacksburg, VA | [`r1-affiliation-virginia-tech`](r1-affiliation-virginia-tech/) |
| 180 | Washington State University | Pullman, WA | [`r1-affiliation-wash-state`](r1-affiliation-wash-state/) |
| 181 | Washington University in St Louis | Saint Louis, MO | [`finder-for-r1-washu-st-louis`](finder-for-r1-washu-st-louis/) |
| 182 | Wayne State University | Detroit, MI | [`finder-for-r1-wayne-state`](finder-for-r1-wayne-state/) |
| 183 | Weill Medical College of Cornell University | New York, NY | [`finder-for-r1-weill-cornell`](finder-for-r1-weill-cornell/) |
| 184 | West Virginia University | Morgantown, WV | [`r1-affiliation-wvu`](r1-affiliation-wvu/) |
| 185 | William & Mary | Williamsburg, VA | [`r1-affiliation-william-and-mary`](r1-affiliation-william-and-mary/) |
| 186 | Worcester Polytechnic Institute | Worcester, MA | [`r1-affiliation-wpi`](r1-affiliation-wpi/) |
| 187 | Yale University | New Haven, CT | [`r1-affiliation-yale`](r1-affiliation-yale/) |

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)

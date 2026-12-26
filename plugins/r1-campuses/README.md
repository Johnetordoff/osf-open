# R1 Campus Finders (Claude)

One Claude plugin for each of the 187 universities on the 2025 Carnegie R1 roster. Each connects to a fixed campus route on the hosted [R1 University Finder](https://r1-research-finder.johnetordoff.chatgpt.site/). No account or API key is needed.

To search several campuses, install the combined [Finder for R1 Universities](../r1-universities/README.md) instead. Install single-campus plugins only for the universities you use, because every enabled plugin adds tools and skills to a session.

```text
/plugin marketplace add Johnetordoff/osf-open
/plugin install finder-for-r1-cornell@osf-open-plugins
```

These plugins find DataCite records whose creator or contributor has the university's ROR. A match does not establish a campus repository deposit, peer review or full-text access. Send public topics only, and respect any reported cooldown. The names and skills match the packages offered on the hosted site.

Guides, licenses and manifests come from `python3 scripts/r1_campuses.py`. To update the skills too, download `/campus/NNN/plugin.zip` for keys 001 through 187 into one folder and add that folder to the command. Then run `python3 scripts/marketplace.py`.

| Key | University | Location | Plugin |
| --- | --- | --- | --- |
| 001 | American University | Washington, DC | [Finder for American University](r1-affiliation-american-u/) |
| 002 | Arizona State University Campus Immersion | Tempe, AZ | [Finder for Arizona State University Campus Immersion](r1-affiliation-arizona-state/) |
| 003 | Auburn University | Auburn, AL | [Finder for Auburn University](r1-affiliation-auburn/) |
| 004 | Baylor College of Medicine | Houston, TX | [Finder for Baylor College of Medicine](finder-for-r1-baylor-medicine/) |
| 005 | Baylor University | Waco, TX | [Finder for Baylor University](finder-for-r1-baylor-university/) |
| 006 | Binghamton University | Vestal, NY | [Finder for Binghamton University](r1-affiliation-binghamton/) |
| 007 | Boston College | Chestnut Hill, MA | [Finder for Boston College](finder-for-r1-boston-college/) |
| 008 | Boston University | Boston, MA | [Finder for Boston University](r1-affiliation-boston-u/) |
| 009 | Brandeis University | Waltham, MA | [Finder for Brandeis University](r1-affiliation-brandeis/) |
| 010 | Brigham Young University | Provo, UT | [Finder for Brigham Young University](r1-affiliation-byu/) |
| 011 | Brown University | Providence, RI | [Finder for Brown University](r1-affiliation-brown/) |
| 012 | California Institute of Technology | Pasadena, CA | [Finder for California Institute of Technology](r1-affiliation-caltech/) |
| 013 | Carnegie Mellon University | Pittsburgh, PA | [Finder for Carnegie Mellon University](finder-for-r1-carnegie-mellon/) |
| 014 | Case Western Reserve University | Cleveland, OH | [Finder for Case Western Reserve University](r1-affiliation-case-western/) |
| 015 | Clemson University | Clemson, SC | [Finder for Clemson University](r1-affiliation-clemson/) |
| 016 | Colorado School of Mines | Golden, CO | [Finder for Colorado School of Mines](r1-affiliation-colorado-mines/) |
| 017 | Colorado State University-Fort Collins | Fort Collins, CO | [Finder for Colorado State University–Fort Collins](r1-affiliation-colorado-state/) |
| 018 | Columbia University in the City of New York | New York, NY | [Finder for Columbia University in the City of New York](r1-affiliation-columbia/) |
| 019 | Cornell University | Ithaca, NY | [Finder for Cornell University](finder-for-r1-cornell/) |
| 020 | CUNY Graduate School and University Center | New York, NY | [Finder for CUNY Graduate School and University Center](r1-affiliation-cuny-gc/) |
| 021 | Dartmouth College | Hanover, NH | [Finder for Dartmouth College](r1-affiliation-dartmouth/) |
| 022 | Drexel University | Philadelphia, PA | [Finder for Drexel University](finder-for-r1-drexel/) |
| 023 | Duke University | Durham, NC | [Finder for Duke University](r1-affiliation-duke/) |
| 024 | East Carolina University | Greenville, NC | [Finder for East Carolina University](finder-for-r1-east-carolina/) |
| 025 | Emory University | Atlanta, GA | [Finder for Emory University](finder-for-r1-emory/) |
| 026 | Florida Atlantic University | Boca Raton, FL | [Finder for Florida Atlantic University](r1-affiliation-fau/) |
| 027 | Florida International University | Miami, FL | [Finder for Florida International University](r1-affiliation-fiu/) |
| 028 | Florida State University | Tallahassee, FL | [Finder for Florida State University](finder-for-r1-florida-state/) |
| 029 | George Mason University | Fairfax, VA | [Finder for George Mason University](r1-affiliation-george-mason/) |
| 030 | George Washington University | Washington, DC | [Finder for George Washington University](finder-for-r1-george-washington/) |
| 031 | Georgetown University | Washington, DC | [Finder for Georgetown University](finder-for-r1-georgetown/) |
| 032 | Georgia Institute of Technology-Main Campus | Atlanta, GA | [Finder for Georgia Institute of Technology–Main Campus](r1-affiliation-georgia-tech/) |
| 033 | Georgia State University | Atlanta, GA | [Finder for Georgia State University](r1-affiliation-georgia-state/) |
| 034 | Harvard University | Cambridge, MA | [Finder for Harvard University](r1-affiliation-harvard/) |
| 035 | Howard University | Washington, DC | [Finder for Howard University](r1-affiliation-howard/) |
| 036 | Indiana University-Bloomington | Bloomington, IN | [Finder for Indiana University–Bloomington](r1-affiliation-iu-bloomington/) |
| 037 | Indiana University-Purdue University-Indianapolis | Indianapolis, IN | [Finder for Indiana University–Purdue University–Indianapolis](finder-for-r1-iu-indianapolis/) |
| 038 | Iowa State University | Ames, IA | [Finder for Iowa State University](r1-affiliation-iowa-state/) |
| 039 | Johns Hopkins University | Baltimore, MD | [Finder for Johns Hopkins University](finder-for-r1-johns-hopkins/) |
| 040 | Kansas State University | Manhattan, KS | [Finder for Kansas State University](r1-affiliation-kansas-state/) |
| 041 | Kent State University at Kent | Kent, OH | [Finder for Kent State University at Kent](finder-for-r1-kent-state/) |
| 042 | Lehigh University | Bethlehem, PA | [Finder for Lehigh University](finder-for-r1-lehigh/) |
| 043 | Louisiana State University and Agricultural & Mechanical College | Baton Rouge, LA | [Finder for Louisiana State University and Agricultural & Mechanical College](r1-affiliation-lsu/) |
| 044 | Loyola University Chicago | Chicago, IL | [Finder for Loyola University Chicago](r1-affiliation-loyola-chicago/) |
| 045 | Massachusetts Institute of Technology | Cambridge, MA | [Finder for Massachusetts Institute of Technology](r1-affiliation-mit/) |
| 046 | Medical University of South Carolina | Charleston, SC | [Finder for Medical University of South Carolina](r1-affiliation-musc/) |
| 047 | Michigan State University | East Lansing, MI | [Finder for Michigan State University](r1-affiliation-michigan-state/) |
| 048 | Michigan Technological University | Houghton, MI | [Finder for Michigan Technological University](r1-affiliation-michigan-tech/) |
| 049 | Mississippi State University | Mississippi State, MS | [Finder for Mississippi State University](r1-affiliation-miss-state/) |
| 050 | Missouri University of Science and Technology | Rolla, MO | [Finder for Missouri University of Science and Technology](finder-for-r1-missouri-s-and-t/) |
| 051 | Montana State University | Bozeman, MT | [Finder for Montana State University](finder-for-r1-montana-state/) |
| 052 | New Jersey Institute of Technology | Newark, NJ | [Finder for New Jersey Institute of Technology](r1-affiliation-njit/) |
| 053 | New Mexico State University-Main Campus | Las Cruces, NM | [Finder for New Mexico State University–Main Campus](r1-affiliation-nmsu/) |
| 054 | New York University | New York, NY | [Finder for New York University](r1-affiliation-nyu/) |
| 055 | North Carolina State University at Raleigh | Raleigh, NC | [Finder for North Carolina State University at Raleigh](finder-for-r1-nc-state/) |
| 056 | North Dakota State University-Main Campus | Fargo, ND | [Finder for North Dakota State University–Main Campus](r1-affiliation-ndsu/) |
| 057 | Northeastern University | Boston, MA | [Finder for Northeastern University](finder-for-r1-northeastern/) |
| 058 | Northern Arizona University | Flagstaff, AZ | [Finder for Northern Arizona University](r1-affiliation-nau/) |
| 059 | Northwestern University | Evanston, IL | [Finder for Northwestern University](r1-affiliation-northwestern/) |
| 060 | Nova Southeastern University | Fort Lauderdale, FL | [Finder for Nova Southeastern University](r1-affiliation-nova-se/) |
| 061 | Ohio State University-Main Campus | Columbus, OH | [Finder for Ohio State University–Main Campus](finder-for-r1-ohio-state/) |
| 062 | Ohio University-Main Campus | Athens, OH | [Finder for Ohio University–Main Campus](r1-affiliation-ohio-u/) |
| 063 | Oklahoma State University-Main Campus | Stillwater, OK | [Finder for Oklahoma State University–Main Campus](r1-affiliation-oklahoma-state/) |
| 064 | Old Dominion University | Norfolk, VA | [Finder for Old Dominion University](r1-affiliation-old-dominion/) |
| 065 | Oregon State University | Corvallis, OR | [Finder for Oregon State University](r1-affiliation-oregon-state/) |
| 066 | Pennsylvania State University-Main Campus | University Park, PA | [Finder for Pennsylvania State University–Main Campus](finder-for-r1-penn-state/) |
| 067 | Princeton University | Princeton, NJ | [Finder for Princeton University](finder-for-r1-princeton/) |
| 068 | Purdue University-Main Campus | West Lafayette, IN | [Finder for Purdue University–Main Campus](r1-affiliation-purdue/) |
| 069 | Rensselaer Polytechnic Institute | Troy, NY | [Finder for Rensselaer Polytechnic Institute](r1-affiliation-rpi/) |
| 070 | Rice University | Houston, TX | [Finder for Rice University](r1-affiliation-rice/) |
| 071 | Rutgers University-New Brunswick | New Brunswick, NJ | [Finder for Rutgers University–New Brunswick](finder-for-r1-rutgers/) |
| 072 | Saint Louis University | Saint Louis, MO | [Finder for Saint Louis University](r1-affiliation-saint-louis-u/) |
| 073 | San Diego State University | San Diego, CA | [Finder for San Diego State University](r1-affiliation-sdsu/) |
| 074 | Southern Illinois University-Carbondale | Carbondale, IL | [Finder for Southern Illinois University–Carbondale](r1-affiliation-siu-carbondale/) |
| 075 | Southern Methodist University | Dallas, TX | [Finder for Southern Methodist University](r1-affiliation-smu/) |
| 076 | Stanford University | Stanford, CA | [Finder for Stanford University](r1-affiliation-stanford/) |
| 077 | Stony Brook University | Stony Brook, NY | [Finder for Stony Brook University](r1-affiliation-stony-brook/) |
| 078 | Syracuse University | Syracuse, NY | [Finder for Syracuse University](r1-affiliation-syracuse/) |
| 079 | Temple University | Philadelphia, PA | [Finder for Temple University](r1-affiliation-temple/) |
| 080 | Texas A&M University-College Station | College Station, TX | [Finder for Texas A&M University–College Station](finder-for-r1-texas-a-and-m/) |
| 081 | Texas Tech University | Lubbock, TX | [Finder for Texas Tech University](finder-for-r1-texas-tech/) |
| 082 | The Catholic University of America | Washington, DC | [Finder for The Catholic University of America](r1-affiliation-catholic-u/) |
| 083 | The University of Alabama | Tuscaloosa, AL | [Finder for The University of Alabama](r1-affiliation-u-alabama/) |
| 084 | The University of Montana | Missoula, MT | [Finder for The University of Montana](r1-affiliation-u-montana/) |
| 085 | The University of Tennessee Health Science Center | Memphis, TN | [Finder for The University of Tennessee Health Science Center](r1-affiliation-uthsc/) |
| 086 | The University of Tennessee-Knoxville | Knoxville, TN | [Finder for The University of Tennessee–Knoxville](r1-affiliation-ut-knoxville/) |
| 087 | The University of Texas at Arlington | Arlington, TX | [Finder for The University of Texas at Arlington](r1-affiliation-ut-arlington/) |
| 088 | The University of Texas at Austin | Austin, TX | [Finder for The University of Texas at Austin](r1-affiliation-ut-austin/) |
| 089 | The University of Texas at Dallas | Richardson, TX | [Finder for The University of Texas at Dallas](finder-for-r1-ut-dallas/) |
| 090 | The University of Texas at El Paso | El Paso, TX | [Finder for The University of Texas at El Paso](r1-affiliation-utep/) |
| 091 | The University of Texas at San Antonio | San Antonio, TX | [Finder for The University of Texas at San Antonio](finder-for-r1-ut-san-antonio/) |
| 092 | The University of Texas Health Science Center at Houston | Houston, TX | [Finder for The University of Texas Health Science Center at Houston](finder-for-r1-uthealth-houston/) |
| 093 | The University of Texas Health Science Center at San Antonio | San Antonio, TX | [Finder for The University of Texas Health Science Center at San Antonio](finder-for-r1-ut-health-san-antonio/) |
| 094 | Tufts University | Medford, MA | [Finder for Tufts University](finder-for-r1-tufts/) |
| 095 | Tulane University of Louisiana | New Orleans, LA | [Finder for Tulane University of Louisiana](finder-for-r1-tulane/) |
| 096 | University at Albany | Albany, NY | [Finder for University at Albany](r1-affiliation-ualbany/) |
| 097 | University at Buffalo | Buffalo, NY | [Finder for University at Buffalo](finder-for-r1-university-at-buffalo/) |
| 098 | University of Alabama at Birmingham | Birmingham, AL | [Finder for University of Alabama at Birmingham](r1-affiliation-uab/) |
| 099 | University of Arizona | Tucson, AZ | [Finder for University of Arizona](r1-affiliation-u-arizona/) |
| 100 | University of Arkansas | Fayetteville, AR | [Finder for University of Arkansas](r1-affiliation-u-arkansas/) |
| 101 | University of California-Berkeley | Berkeley, CA | [Finder for University of California, Berkeley](finder-for-r1-uc-berkeley/) |
| 102 | University of California-Davis | Davis, CA | [Finder for University of California, Davis](r1-affiliation-uc-davis/) |
| 103 | University of California-Irvine | Irvine, CA | [Finder for University of California, Irvine](r1-affiliation-uc-irvine/) |
| 104 | University of California-Los Angeles | Los Angeles, CA | [Finder for University of California, Los Angeles](r1-affiliation-ucla/) |
| 105 | University of California-Merced | Merced, CA | [Finder for University of California, Merced](r1-affiliation-uc-merced/) |
| 106 | University of California-Riverside | Riverside, CA | [Finder for University of California, Riverside](r1-affiliation-uc-riverside/) |
| 107 | University of California-San Diego | La Jolla, CA | [Finder for University of California, San Diego](r1-affiliation-uc-san-diego/) |
| 108 | University of California-San Francisco | San Francisco, CA | [Finder for University of California, San Francisco](finder-for-r1-uc-san-francisco/) |
| 109 | University of California-Santa Barbara | Santa Barbara, CA | [Finder for University of California, Santa Barbara](finder-for-r1-uc-santa-barbara/) |
| 110 | University of California-Santa Cruz | Santa Cruz, CA | [Finder for University of California, Santa Cruz](finder-for-r1-uc-santa-cruz/) |
| 111 | University of Central Florida | Orlando, FL | [Finder for University of Central Florida](r1-affiliation-ucf/) |
| 112 | University of Chicago | Chicago, IL | [Finder for University of Chicago](r1-affiliation-uchicago/) |
| 113 | University of Cincinnati-Main Campus | Cincinnati, OH | [Finder for University of Cincinnati–Main Campus](r1-affiliation-u-cincinnati/) |
| 114 | University of Colorado Boulder | Boulder, CO | [Finder for University of Colorado Boulder](r1-affiliation-cu-boulder/) |
| 115 | University of Colorado Denver/Anschutz Medical Campus | Denver, CO | [Finder for University of Colorado Denver/Anschutz Medical Campus](r1-affiliation-cu-denver-amc/) |
| 116 | University of Connecticut | Storrs, CT | [Finder for University of Connecticut](r1-affiliation-uconn/) |
| 117 | University of Dayton | Dayton, OH | [Finder for University of Dayton](r1-affiliation-u-dayton/) |
| 118 | University of Delaware | Newark, DE | [Finder for University of Delaware](r1-affiliation-u-delaware/) |
| 119 | University of Denver | Denver, CO | [Finder for University of Denver](r1-affiliation-u-denver/) |
| 120 | University of Florida | Gainesville, FL | [Finder for University of Florida](finder-for-r1-u-florida/) |
| 121 | University of Georgia | Athens, GA | [Finder for University of Georgia](finder-for-r1-u-georgia/) |
| 122 | University of Hawaii at Manoa | Honolulu, HI | [Finder for University of Hawaiʻi at Mānoa](r1-affiliation-uh-manoa/) |
| 123 | University of Houston | Houston, TX | [Finder for University of Houston](finder-for-r1-u-houston/) |
| 124 | University of Idaho | Moscow, ID | [Finder for University of Idaho](r1-affiliation-u-idaho/) |
| 125 | University of Illinois Chicago | Chicago, IL | [Finder for University of Illinois Chicago](r1-affiliation-uic/) |
| 126 | University of Illinois Urbana-Champaign | Champaign, IL | [Finder for University of Illinois Urbana–Champaign](r1-affiliation-uiuc/) |
| 127 | University of Iowa | Iowa City, IA | [Finder for University of Iowa](r1-affiliation-u-iowa/) |
| 128 | University of Kansas | Lawrence, KS | [Finder for University of Kansas](r1-affiliation-u-kansas/) |
| 129 | University of Kentucky | Lexington, KY | [Finder for University of Kentucky](r1-affiliation-u-kentucky/) |
| 130 | University of Louisiana at Lafayette | Lafayette, LA | [Finder for University of Louisiana at Lafayette](r1-affiliation-ul-lafayette/) |
| 131 | University of Louisville | Louisville, KY | [Finder for University of Louisville](r1-affiliation-u-louisville/) |
| 132 | University of Maine | Orono, ME | [Finder for University of Maine](finder-for-r1-u-maine/) |
| 133 | University of Maryland-Baltimore County | Baltimore, MD | [Finder for University of Maryland, Baltimore County](finder-for-r1-umbc/) |
| 134 | University of Maryland-College Park | College Park, MD | [Finder for University of Maryland, College Park](r1-affiliation-umd/) |
| 135 | University of Maryland, Baltimore | Baltimore, MD | [Finder for University of Maryland, Baltimore](r1-affiliation-umb/) |
| 136 | University of Massachusetts-Amherst | Amherst, MA | [Finder for University of Massachusetts–Amherst](r1-affiliation-umass-amherst/) |
| 137 | University of Massachusetts-Boston | Boston, MA | [Finder for University of Massachusetts–Boston](r1-affiliation-umass-boston/) |
| 138 | University of Massachusetts-Lowell | Lowell, MA | [Finder for University of Massachusetts–Lowell](finder-for-r1-umass-lowell/) |
| 139 | University of Memphis | Memphis, TN | [Finder for University of Memphis](r1-affiliation-u-memphis/) |
| 140 | University of Miami | Coral Gables, FL | [Finder for University of Miami](r1-affiliation-u-miami/) |
| 141 | University of Michigan-Ann Arbor | Ann Arbor, MI | [Finder for University of Michigan–Ann Arbor](finder-for-r1-u-michigan/) |
| 142 | University of Minnesota-Twin Cities | Minneapolis, MN | [Finder for University of Minnesota–Twin Cities](finder-for-r1-u-minnesota/) |
| 143 | University of Mississippi | University, MS | [Finder for University of Mississippi](r1-affiliation-ole-miss/) |
| 144 | University of Missouri-Columbia | Columbia, MO | [Finder for University of Missouri–Columbia](finder-for-r1-mizzou/) |
| 145 | University of Missouri-Kansas City | Kansas City, MO | [Finder for University of Missouri–Kansas City](finder-for-r1-umkc/) |
| 146 | University of Nebraska Medical Center | Omaha, NE | [Finder for University of Nebraska Medical Center](finder-for-r1-unmc/) |
| 147 | University of Nebraska-Lincoln | Lincoln, NE | [Finder for University of Nebraska–Lincoln](r1-affiliation-unl/) |
| 148 | University of Nevada-Las Vegas | Las Vegas, NV | [Finder for University of Nevada–Las Vegas](r1-affiliation-unlv/) |
| 149 | University of Nevada-Reno | Reno, NV | [Finder for University of Nevada–Reno](r1-affiliation-unr/) |
| 150 | University of New Hampshire-Main Campus | Durham, NH | [Finder for University of New Hampshire–Main Campus](r1-affiliation-unh/) |
| 151 | University of New Mexico-Main Campus | Albuquerque, NM | [Finder for University of New Mexico–Main Campus](r1-affiliation-unm/) |
| 152 | University of North Carolina at Chapel Hill | Chapel Hill, NC | [Finder for University of North Carolina at Chapel Hill](r1-affiliation-unc-chapel-hill/) |
| 153 | University of North Carolina at Charlotte | Charlotte, NC | [Finder for University of North Carolina at Charlotte](r1-affiliation-unc-charlotte/) |
| 154 | University of North Dakota | Grand Forks, ND | [Finder for University of North Dakota](finder-for-r1-u-north-dakota/) |
| 155 | University of North Texas | Denton, TX | [Finder for University of North Texas](r1-affiliation-unt/) |
| 156 | University of Notre Dame | Notre Dame, IN | [Finder for University of Notre Dame](r1-affiliation-notre-dame/) |
| 157 | University of Oklahoma-Norman Campus | Norman, OK | [Finder for University of Oklahoma–Norman Campus](finder-for-r1-u-oklahoma/) |
| 158 | University of Oregon | Eugene, OR | [Finder for University of Oregon](r1-affiliation-u-oregon/) |
| 159 | University of Pennsylvania | Philadelphia, PA | [Finder for University of Pennsylvania](finder-for-r1-upenn/) |
| 160 | University of Pittsburgh-Pittsburgh Campus | Pittsburgh, PA | [Finder for University of Pittsburgh–Pittsburgh Campus](r1-affiliation-pitt/) |
| 161 | University of Rhode Island | Kingston, RI | [Finder for University of Rhode Island](finder-for-r1-u-rhode-island/) |
| 162 | University of Rochester | Rochester, NY | [Finder for University of Rochester](r1-affiliation-u-rochester/) |
| 163 | University of South Carolina-Columbia | Columbia, SC | [Finder for University of South Carolina–Columbia](r1-affiliation-uofsc/) |
| 164 | University of South Florida | Tampa, FL | [Finder for University of South Florida](finder-for-r1-u-south-florida/) |
| 165 | University of Southern California | Los Angeles, CA | [Finder for University of Southern California](r1-affiliation-usc/) |
| 166 | University of Southern Mississippi | Hattiesburg, MS | [Finder for University of Southern Mississippi](r1-affiliation-southern-miss/) |
| 167 | University of Texas Southwestern Medical Center | Dallas, TX | [Finder for University of Texas Southwestern Medical Center](finder-for-r1-ut-southwestern/) |
| 168 | University of Toledo | Toledo, OH | [Finder for University of Toledo](r1-affiliation-u-toledo/) |
| 169 | University of Utah | Salt Lake City, UT | [Finder for University of Utah](r1-affiliation-u-utah/) |
| 170 | University of Vermont | Burlington, VT | [Finder for University of Vermont](r1-affiliation-u-vermont/) |
| 171 | University of Virginia-Main Campus | Charlottesville, VA | [Finder for University of Virginia–Main Campus](finder-for-r1-u-virginia/) |
| 172 | University of Washington-Seattle Campus | Seattle, WA | [Finder for University of Washington–Seattle Campus](r1-affiliation-uw-seattle/) |
| 173 | University of Wisconsin-Madison | Madison, WI | [Finder for University of Wisconsin–Madison](r1-affiliation-uw-madison/) |
| 174 | University of Wisconsin-Milwaukee | Milwaukee, WI | [Finder for University of Wisconsin–Milwaukee](r1-affiliation-uw-milwaukee/) |
| 175 | University of Wyoming | Laramie, WY | [Finder for University of Wyoming](r1-affiliation-u-wyoming/) |
| 176 | Utah State University | Logan, UT | [Finder for Utah State University](r1-affiliation-utah-state/) |
| 177 | Vanderbilt University | Nashville, TN | [Finder for Vanderbilt University](r1-affiliation-vanderbilt/) |
| 178 | Virginia Commonwealth University | Richmond, VA | [Finder for Virginia Commonwealth University](r1-affiliation-vcu/) |
| 179 | Virginia Polytechnic Institute and State University | Blacksburg, VA | [Finder for Virginia Polytechnic Institute and State University](r1-affiliation-virginia-tech/) |
| 180 | Washington State University | Pullman, WA | [Finder for Washington State University](r1-affiliation-wash-state/) |
| 181 | Washington University in St Louis | Saint Louis, MO | [Finder for Washington University in St. Louis](finder-for-r1-washu-st-louis/) |
| 182 | Wayne State University | Detroit, MI | [Finder for Wayne State University](finder-for-r1-wayne-state/) |
| 183 | Weill Medical College of Cornell University | New York, NY | [Finder for Weill Medical College of Cornell University](finder-for-r1-weill-cornell/) |
| 184 | West Virginia University | Morgantown, WV | [Finder for West Virginia University](r1-affiliation-wvu/) |
| 185 | William & Mary | Williamsburg, VA | [Finder for William & Mary](r1-affiliation-william-and-mary/) |
| 186 | Worcester Polytechnic Institute | Worcester, MA | [Finder for Worcester Polytechnic Institute](r1-affiliation-wpi/) |
| 187 | Yale University | New Haven, CT | [Finder for Yale University](r1-affiliation-yale/) |

---

We are independent of the Center for Open Science (COS). COS does not operate or endorse this initiative. These universities do not sponsor or endorse these tools. [About the Open Scholarship Framework](https://openscholarshipframework.org/about/)

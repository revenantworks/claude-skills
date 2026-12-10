// America in Maps, Part One: Discovery. Scene data.
// cam: [fraction, lon, lat, zoom]. A first key after 0 flies from the previous scene's camera.
// Item timing: a = appear, b = finish drawing or moving, e = start fading out (fractions of the scene).
const SCENES = [
{ id:'open', card:{kicker:'AMERICA IN MAPS', title:'Part One: Discovery', sub:'From the first peoples to Jamestown'},
  min:15, cam:[[0,-98,41,0.42],[1,-97,40,0.5]], items:[],
  narr:"Before there was a United States, before these lands even had a name, there was a continent, and the long story of the people who found it. This is that story, told in maps." },

{ id:'beringia', title:'The First Peoples', date:'Ice Age', where:'c. 23,000 to 13,000 years ago',
  cam:[[0.1,-168,63,0.9],[0.5,-152,58,0.62],[1,-122,46,0.5]],
  items:[
    {t:'zone', c:'MIG', style:'land', a:0.05, pts:[[176,64.5],[178,67.5],[-178,70],[-170,71.5],[-160,71],[-156,69],[-162,66],[-166,62],[-170,58],[-176,58.5],[178,61],[175,62.5]], label:'BERINGIA', at:[-172,63.8]},
    {t:'zone', c:'ICE', style:'ice', a:0.12, pts:[[-150,62],[-140,63],[-132,62],[-124,58],[-118,53],[-115.5,49],[-119,47],[-123,47.5],[-127,51],[-133,56],[-140,59],[-147,60.5]], label:'CORDILLERAN ICE', at:[-131,57.2], s:24, ls:6},
    {t:'zone', c:'ICE', style:'ice', a:0.16, pts:[[-113,62],[-110.5,58],[-112,54],[-112.5,50],[-109,47.5],[-100,46],[-96,43],[-93,40],[-89,38.5],[-85,39.2],[-82,40],[-78,41.5],[-74,40.7],[-70,41.5],[-66,44],[-60,46],[-55,50],[-58,56],[-62,61],[-70,64],[-80,68],[-95,72],[-112,74],[-125,72],[-128,68],[-120,64]], label:'LAURENTIDE ICE SHEET', at:[-92,58]},
    {t:'text', at:[-150,44], txt:'PACIFIC OCEAN', s:30, a:0.1, ls:12, c:'SEA'},
    {t:'route', c:'MIG', kind:'land', w:12, a:0.26, b:0.6, pts:[[171,64.5],[-172,65.3],[-165,60.5],[-155,57.5],[-146,59.6],[-138,57.3],[-133,53.5],[-128,49],[-124.5,44],[-124,40],[-121,35.5],[-117.5,32.6],[-114,29],[-110,25]]},
    {t:'text', at:[-133.5,46], txt:'Coastal route', s:26, a:0.42, italic:true, c:'MIG'},
    {t:'route', c:'MIG', kind:'land', w:10, a:0.5, b:0.78, pts:[[-150,66.5],[-142,66.5],[-132,63.5],[-123,60],[-117,55],[-114.5,50],[-110,45],[-105,40],[-100,36]]},
    {t:'text', at:[-106,52.5], txt:'Ice-free corridor', s:26, a:0.62, italic:true, c:'MIG'},
    {t:'site', at:[-106.3,32.8], kind:'star', c:'MIG', label:'White Sands', sub:'footprints, 21,000 to 23,000 years old', a:0.8}
  ],
  narr:"During the last Ice Age, so much of Earth's water was locked in glaciers that sea levels fell by more than a hundred meters. Between Siberia and Alaska, a land bridge emerged: Beringia. Across it, and along its coasts, came the first people to reach the Americas. Some moved south along the Pacific shore by boat and on foot. Later, as the ice retreated, a corridor opened between the great ice sheets into the heart of the continent. Footprints pressed into an ancient lakebed at White Sands, New Mexico, date to between twenty-one and twenty-three thousand years ago. People were here far earlier than once believed." },

{ id:'nations', title:'A World of Nations', date:'c. 1500', where:'Before contact',
  cam:[[0.1,-96,38.5,0.98],[1,-94,38,1.06]],
  items:[
    {t:'zone', c:'NT', a:0.12, pts:[[-95,37.5],[-91,40.5],[-89,41.5],[-86.5,38.5],[-84,36.5],[-80.5,35.5],[-81,32.5],[-84,30.8],[-88,30.8],[-91.5,30.5],[-94,32],[-95.5,34.5]], label:'MISSISSIPPIAN WORLD', at:[-88.6,34.2], grow:[-90,38.6]},
    {t:'site', at:[-90.06,38.66], kind:'city', c:'NT', label:'Cahokia', sub:'at its peak c. 1100', a:0.2, side:'l'},
    {t:'zone', c:'NT', a:0.36, pts:[[-109.5,37.8],[-105.5,37.5],[-104.8,35.5],[-106,33],[-108.8,33.8],[-111.5,35],[-111.5,36.8]], label:'PUEBLO PEOPLES', at:[-108,36.1]},
    {t:'text', at:[-101,42.6], txt:'PLAINS NATIONS', s:30, a:0.44, ls:10, c:'NT'},
    {t:'zone', c:'NT', a:0.52, pts:[[-79.5,43.2],[-76,43.8],[-74,43.2],[-73.7,42.3],[-75.2,41.9],[-78,42],[-79.7,42.3]], label:'HAUDENOSAUNEE', at:[-76.6,44.6]},
    {t:'text', at:[-70.8,45.6], txt:'ALGONQUIAN PEOPLES', s:22, a:0.58, ls:6, c:'NT'},
    {t:'zone', c:'NT', a:0.66, pts:[[-82.9,27.6],[-81.5,27.4],[-80.7,26],[-81.2,25.2],[-82,25.9],[-82.4,26.8]], label:'CALUSA', at:[-84.6,26.6]},
    {t:'zone', c:'NT', a:0.72, pts:[[-121,35.2],[-119.2,35],[-118.6,34.1],[-119.6,33.9],[-120.6,34.5]], label:'CHUMASH', at:[-120,36.2]},
  ],
  narr:"By 1500, North America was home to millions of people speaking hundreds of languages. Along the Mississippi, mound-building societies had raised Cahokia, a city that around the year 1100 may have rivaled London in size. In the Southwest, Pueblo communities farmed the desert from towns of stone and adobe. In the Northeast, the Haudenosaunee had joined five nations into one confederacy. On the Florida coast, the Calusa ruled the waters from towns built of shell. This was not an empty wilderness. It was a world of nations, trade, and rivalry, and it was about to be found again." },

{ id:'norse', title:'The Norse', date:'c. 1000', where:'The North Atlantic',
  cam:[[0.12,-36,61,0.6],[0.55,-48,59,0.62],[1,-57,53,0.95]],
  items:[
    {t:'site', at:[-21.9,64.1], kind:'dot', c:'NO', label:'Iceland', sub:'settled c. 870', a:0.06},
    {t:'route', c:'NO', kind:'sea', a:0.12, b:0.3, pts:[[-22,64],[-30,63],[-40,60.6],[-45.5,61.1]]},
    {t:'site', at:[-45.5,61.15], kind:'dot', c:'NO', label:'Greenland', sub:'Erik the Red, c. 985', a:0.3, side:'l'},
    {t:'route', c:'NO', kind:'sea', a:0.36, b:0.7, pts:[[-45.5,61.1],[-53,64],[-61,66.3],[-60.5,60],[-57,55],[-55.6,51.7]]},
    {t:'text', at:[-67,67.5], txt:'HELLULAND', s:26, a:0.45, ls:8, c:'NO'},
    {t:'text', at:[-65,57], txt:'MARKLAND', s:26, a:0.55, ls:8, c:'NO'},
    {t:'text', at:[-60,47.6], txt:'VINLAND', s:30, a:0.66, ls:8, c:'NO'},
    {t:'site', at:[-55.53,51.6], kind:'fort', c:'NO', label:"L'Anse aux Meadows", sub:'Norse camp, timber cut in 1021', a:0.7},
    {t:'text', at:[-36,47], txt:'ATLANTIC OCEAN', s:30, a:0.1, ls:12, c:'SEA'}
  ],
  narr:"Five centuries before Columbus, Norse sailors had already crossed the North Atlantic. From Iceland, Erik the Red founded settlements in Greenland around 985. His son, Leif Erikson, sailed farther west around the year 1000, naming the lands he passed Helluland, Markland, and Vinland. At L'Anse aux Meadows in Newfoundland, archaeologists uncovered a Norse camp, and tree rings in its cut timber point to the year 1021. But the Norse were few and far from home, and they clashed with the people they met. The camp was soon abandoned, and the voyages faded into saga." },

{ id:'columbus', title:'Columbus', date:'1492', where:'The Bahamas',
  cam:[[0.1,-40,30,0.42],[0.72,-58,26,0.44],[1,-75,22.5,1.15]],
  items:[
    {t:'site', at:[-6.9,37.2], kind:'dot', c:'SP', label:'Palos', sub:'3 August 1492', a:0.06, side:'l'},
    {t:'route', c:'SP', kind:'sea', a:0.1, b:0.62, pts:[[-6.9,37.2],[-12,33],[-17.1,28.1],[-30,27.2],[-45,26.5],[-60,25.6],[-74.4,24.05]]},
    {t:'site', at:[-17.1,28.1], kind:'dot', c:'SP', label:'Canary Islands', a:0.2, side:'b'},
    {t:'text', at:[-38,33], txt:'ATLANTIC OCEAN', s:30, a:0.1, ls:12, c:'SEA'},
    {t:'site', at:[-74.5,24.05], kind:'star', c:'SP', label:'Guanahani', sub:'12 October 1492', a:0.62},
    {t:'route', c:'SP', kind:'sea', a:0.7, b:0.9, pts:[[-74.4,24.05],[-75.4,22.6],[-75.8,21.15],[-74.2,20.2],[-73.4,19.85],[-72.1,19.8]]},
    {t:'text', at:[-78.8,21.6], txt:'CUBA', s:24, a:0.78, ls:8, c:'INK'},
    {t:'text', at:[-71,19.1], txt:'HISPANIOLA', s:24, a:0.88, ls:8, c:'INK'},
    {t:'text', at:[-76.6,25.6], txt:'LUCAYAN & TAÍNO PEOPLES', s:20, a:0.66, ls:5, c:'NT'}
  ],
  narr:"In 1492, sailing for Spain's Catholic Monarchs, Christopher Columbus crossed the Atlantic in search of a western route to Asia. On October 12, his three ships reached an island in the Bahamas that its Lucayan people called Guanahani. He sailed on to Cuba and Hispaniola. Across four voyages, Columbus never set foot in what is now the United States. But his landfall opened the door. Within a generation, Spain, France, and England would all race to claim the lands to the north." },

{ id:'cabot', title:'John Cabot', date:'1497', where:'Newfoundland',
  cam:[[0.12,-28,51,0.52],[1,-50,49,0.85]],
  items:[
    {t:'text', at:[-1.6,52.8], txt:'ENGLAND', s:26, a:0.04, ls:10, c:'EN'},
    {t:'site', at:[-2.6,51.45], kind:'dot', c:'EN', label:'Bristol', sub:'May 1497', a:0.06, side:'b'},
    {t:'route', c:'EN', kind:'sea', a:0.1, b:0.68, pts:[[-2.6,51.45],[-10,51.6],[-30,52],[-45,51],[-53.1,48.7]]},
    {t:'site', at:[-53.1,48.7], kind:'star', c:'EN', label:'Landfall, 24 June 1497', sub:'Newfoundland or Cape Breton', a:0.68, side:'l'},
    {t:'text', at:[-30,46], txt:'ATLANTIC OCEAN', s:30, a:0.1, ls:12, c:'SEA'}
  ],
  narr:"Five years later, John Cabot, a Venetian navigator sailing for England's Henry the Seventh, set out from Bristol aboard the Matthew. In June of 1497 he made landfall, most likely in Newfoundland or on Cape Breton Island. He stayed only briefly, but his voyage became the foundation of England's claim to North America. Cabot sailed again the next year and vanished from the record." },

{ id:'ponce', title:'Ponce de León', date:'1513 · 1521', where:'La Florida',
  cam:[[0.12,-74.5,24.5,1.05],[0.55,-80.5,26.5,2.1],[1,-82,26,2.4]],
  items:[
    {t:'site', at:[-67.1,18.25], kind:'dot', c:'SP', label:'Puerto Rico', a:0.05, side:'b'},
    {t:'route', c:'SP', kind:'sea', a:0.08, b:0.36, pts:[[-67.2,18.6],[-69,21],[-73,24.5],[-77.5,27.6],[-80.4,28.6]]},
    {t:'site', at:[-80.5,28.6], kind:'star', c:'SP', label:'La Florida', sub:'landfall, April 1513', a:0.36},
    {t:'route', c:'SP', kind:'sea', a:0.4, b:0.6, pts:[[-80.3,28.5],[-79.95,26.8],[-80.2,25.4],[-81.5,24.45],[-82.25,25.3],[-82.3,26.4]]},
    {t:'site', at:[-81.85,25.9], kind:'battle', c:'NT', label:'Ships driven off', sub:'1513', a:0.6, side:'l'},
    {t:'route', c:'SP', kind:'sea', a:0.7, b:0.84, pts:[[-82.4,23.2],[-82.6,24.6],[-82.45,26.1],[-82.2,26.6]]},
    {t:'site', at:[-82.35,23.13], kind:'dot', c:'SP', label:'Havana', a:0.92, side:'r'},
    {t:'site', at:[-82.1,26.75], kind:'battle', c:'SP', label:'Battle, 1521', sub:'Ponce de León mortally wounded', a:0.84, side:'r'},
    {t:'text', at:[-84.6,24.6], txt:'GULF OF MEXICO', s:24, a:0.2, ls:10, c:'SEA'}
  ],
  narr:"In 1513, Juan Ponce de León, the former governor of Puerto Rico, sailed north into unknown waters. In April he struck a long, green coast he named La Florida. Turning south, he rounded the Keys and met the Calusa, who drove his ships away. Ponce de León returned in 1521 to plant a colony on the Gulf coast. The Calusa attacked again. Struck by an arrow, he was carried to Cuba, where he died." },

{ id:'verrazzano', title:'Verrazzano', date:'1524', where:'The Atlantic coast',
  cam:[[0.12,-52,36,0.55],[0.45,-74,36,1.0],[1,-71,41,1.3]],
  items:[
    {t:'route', c:'FR', kind:'sea', a:0.05, b:0.33, pts:[[-16.9,32.6],[-30,32.6],[-50,33],[-65,33.6],[-77.9,33.85]]},
    {t:'site', at:[-77.95,33.85], kind:'star', c:'FR', label:'Cape Fear', sub:'March 1524', a:0.33, side:'l'},
    {t:'route', c:'FR', kind:'sea', a:0.36, b:0.92, pts:[[-77.9,33.85],[-76.4,34.4],[-75.3,35.4],[-75.5,37],[-74.3,39.4],[-73.9,40.4],[-73.3,40.6],[-71.4,41.3],[-70,41.6],[-69.8,43.5],[-67,44.5],[-62,45.6],[-56,47]]},
    {t:'site', at:[-74.05,40.65], kind:'star', c:'FR', label:'New York Harbor', sub:'17 April 1524', a:0.58, side:'l'},
    {t:'site', at:[-71.35,41.6], kind:'dot', c:'FR', label:'Narragansett Bay', a:0.68, side:'t'},
    {t:'text', at:[-66,37.5], txt:'ATLANTIC OCEAN', s:30, a:0.1, ls:12, c:'SEA'}
  ],
  narr:"France joined the race in 1524. Giovanni da Verrazzano, sailing for King Francis the First, reached the coast near Cape Fear and charted his way north. On April 17 he became the first European known to enter New York Harbor. He went on to Narragansett Bay and the coast of Maine. This was not Asia. It was a vast new continent standing in the way." },

{ id:'narvaez', title:'Narváez and Cabeza de Vaca', date:'1528 – 1536', where:'The Gulf coast',
  cam:[[0.1,-86.5,29.2,1.25],[0.5,-91.5,29.4,1.1],[1,-99.5,28,0.8]],
  items:[
    {t:'site', at:[-82.75,27.78], kind:'star', c:'SP', label:'Landing, April 1528', sub:'300 men march inland', a:0.05, side:'r'},
    {t:'zone', c:'NT', a:0.18, pts:[[-84.9,30.75],[-83.7,30.85],[-83.55,30.2],[-84.6,30.08]], label:'APALACHEE', at:[-84.2,31.3]},
    {t:'route', c:'SP', kind:'land', a:0.08, b:0.26, pts:[[-82.75,27.78],[-82.45,28.6],[-82.7,29.5],[-83.6,30.2],[-84.28,30.45]]},
    {t:'route', c:'SP', kind:'sea', a:0.3, b:0.5, raft:true, pts:[[-84.2,30.05],[-85.5,29.65],[-87.5,30.2],[-89.4,30.05],[-89.3,29.15],[-91.5,29.25],[-93.5,29.6],[-94.8,29.28]]},
    {t:'storm', at:[-88.6,28.6], r:70, a:0.36, e:0.5},
    {t:'site', at:[-94.8,29.27], kind:'dot', c:'SP', label:'Galveston Island', sub:'November 1528, castaways', a:0.5, side:'b'},
    {t:'route', c:'SP', kind:'land', w:7, dash:true, a:0.58, b:0.9, pts:[[-94.8,29.3],[-97.5,28.6],[-99.5,27.3],[-101.5,28.8],[-104.4,29.6],[-106.5,30.5],[-108.5,29],[-109.5,27.2],[-108.6,26],[-107.4,24.8]]},
    {t:'text', at:[-99,31.2], txt:'Eight years on foot', s:26, a:0.66, italic:true, c:'SP'},
    {t:'site', at:[-107.4,24.8], kind:'dot', c:'SP', label:'Culiacán, 1536', sub:'four survivors reach New Spain', a:0.9, side:'l'},
    {t:'text', at:[-89.5,25.4], txt:'GULF OF MEXICO', s:26, a:0.2, ls:10, c:'SEA'}
  ],
  narr:"In April 1528, Pánfilo de Narváez landed near Tampa Bay with orders to conquer Florida. He marched three hundred men inland and lost contact with his ships for good. Desperate, the survivors built rafts and tried to sail along the Gulf coast to Mexico. Storms scattered them, and a handful washed ashore near Galveston Island. For years, Álvar Núñez Cabeza de Vaca and three companions, among them an enslaved Moroccan named Estevanico, lived among the peoples of Texas, first as captives, then as traders and healers. In 1536 they finally walked into Spanish territory. Of the three hundred who marched inland, they were the only four to survive." },

{ id:'desoto', title:'Hernando de Soto', date:'1539 – 1543', where:'The Southeast',
  cam:[[0.05,-84,31.5,1.25],[0.27,-84.5,33.2,1.4],[0.35,-87.38,31.9,90],[0.56,-87.38,31.9,96],[0.64,-89,33.4,1.45],[0.82,-91.5,34,1.25],[1,-91,30.5,0.95]],
  items:[
    {t:'site', at:[-82.6,27.85], kind:'star', c:'SP', label:'Landing, May 1539', sub:'some 600 soldiers', a:0.04, side:'r', e:0.33},
    {t:'route', c:'SP', kind:'land', a:0.05, b:0.33, pts:[[-82.6,27.9],[-82.4,28.9],[-82.6,29.7],[-83.6,30.25],[-84.28,30.45],[-83.6,31.6],[-82.8,32.4],[-81.6,33.5],[-80.6,34.25],[-81.5,35.2],[-81.7,35.75],[-83.2,35.6],[-84.2,35.3],[-84.85,34.5],[-85.9,33.6],[-86.7,32.6],[-87.35,31.95]]},
    {t:'site', at:[-84.28,30.45], kind:'dot', c:'NT', label:'Anhaica', sub:'winter 1539 to 1540', a:0.12, side:'b', e:0.33},
    {t:'site', at:[-80.6,34.25], kind:'dot', c:'NT', label:'Cofitachequi', a:0.2, side:'r', e:0.33},
    {t:'site', at:[-84.85,34.5], kind:'dot', c:'NT', label:'Coosa', a:0.27, side:'l', e:0.33},
    {t:'woods', at:[-87.38,31.9], r:0.2, n:140, a:0.33, e:0.6},
    {t:'river', pts:[[-87.75,31.8],[-87.62,31.83],[-87.52,31.81],[-87.44,31.835],[-87.36,31.82],[-87.28,31.845],[-87.18,31.83],[-87.05,31.85]], a:0.33, e:0.6},
    {t:'site', at:[-87.38,31.9], kind:'fort', c:'NT', label:'Mabila', sub:'18 October 1540', a:0.36, side:'b', big:true, e:0.6},
    {t:'unit', c:'SP', from:[-87.2,32.0], to:[-87.3,31.945], a:0.37, b:0.42, label:'De Soto', lu:true, e:0.6},
    {t:'unit', c:'NT', from:[-87.39,31.9], to:[-87.34,31.926], a:0.43, b:0.46, label:'Tascalusa’s warriors', e:0.6},
    {t:'clash', at:[-87.32,31.936], a:0.45, e:0.6},
    {t:'unit', c:'SP', cav:true, from:[-87.56,31.8], to:[-87.44,31.86], a:0.46, b:0.5, label:'Cavalry', e:0.6},
    {t:'unit', c:'SP', cav:true, from:[-87.2,31.8], to:[-87.33,31.86], a:0.46, b:0.5, label:'Cavalry', e:0.6},
    {t:'fire', at:[-87.38,31.9], a:0.5, e:0.6},
    {t:'route', c:'SP', kind:'land', a:0.6, b:0.8, pts:[[-87.38,31.92],[-88.2,33],[-88.75,34.2],[-89.9,34.6],[-90.5,34.7],[-91.4,35.3],[-92.6,35],[-93.3,34.5],[-92.4,33.6],[-91.4,31.65]]},
    {t:'site', at:[-87.39,31.9], kind:'battle', c:'NT', label:'Mabila, 1540', a:0.61, side:'b'},
    {t:'site', at:[-88.75,34.2], kind:'dot', c:'NT', label:'Chicaza', sub:'winter 1540 to 1541', a:0.65, side:'r'},
    {t:'site', at:[-90.45,34.75], kind:'star', c:'SP', label:'Mississippi River', sub:'May 1541', a:0.7, side:'t'},
    {t:'site', at:[-91.4,31.6], kind:'dot', c:'SP', label:'De Soto dies, May 1542', sub:'his body sunk in the river', a:0.8, side:'l'},
    {t:'route', c:'SP', kind:'land', w:6, dash:true, a:0.82, b:0.89, pts:[[-91.4,31.6],[-93.5,32.6],[-95.5,32.2],[-96.4,31.5],[-95.2,32.6],[-93,32.9],[-91.4,32]]},
    {t:'route', c:'SP', kind:'sea', a:0.89, b:0.99, pts:[[-91.3,31.5],[-91.4,30.8],[-90.4,29.6],[-89.25,29.15],[-91,28.9],[-94,29.3],[-97,27],[-97.6,24],[-97.9,22.3]]},
    {t:'site', at:[-97.9,22.25], kind:'dot', c:'SP', label:'Pánuco, 1543', sub:'about 300 survivors', a:0.98, side:'l'}
  ],
  narr:"In May 1539, Hernando de Soto landed near Tampa Bay with some six hundred soldiers, horses, war dogs, and a herd of pigs. For four years his army wandered the Southeast in search of gold, seizing food, guides, and captives from the chiefdoms in its path. He wintered among the Apalachee, then pushed north to Cofitachequi and across the mountains to Coosa. In October 1540, at the walled town of Mabila, the paramount chief Tascalusa sprang a trap. Thousands of warriors poured out against the Spanish. De Soto's cavalry cut them off, and the town was put to the torch. It was among the bloodiest battles ever fought on North American soil. The army pressed on, and in May 1541 it reached the Mississippi River. A year later De Soto died of fever on its banks, and his men sank his body in the river to hide his death. Some three hundred survivors escaped downriver to Mexico. In their wake, many historians believe, came epidemic disease that hollowed out the chiefdoms they had passed." },

{ id:'coronado', title:'Coronado', date:'1540 – 1542', where:'The Southwest',
  cam:[[0.08,-106,30,0.95],[0.3,-109.5,35,1.9],[0.55,-107.5,35.5,1.6],[0.8,-102,37,1.3],[1,-104,33,1.0]],
  items:[
    {t:'route', c:'SP', kind:'land', a:0.04, b:0.28, pts:[[-104.9,21.2],[-107.4,24.8],[-109,27.5],[-110,30.5],[-109.3,33],[-108.95,34.94]]},
    {t:'site', at:[-104.9,21.2], kind:'dot', c:'SP', label:'Compostela', sub:'February 1540', a:0.04, side:'r'},
    {t:'route', c:'SP', kind:'sea', a:0.14, b:0.36, pts:[[-105.6,20.6],[-109.6,23.6],[-110.6,26],[-112.3,28.8],[-113.7,30.6],[-114.75,31.8],[-114.6,32.7]]},
    {t:'site', at:[-114.6,32.7], kind:'dot', c:'SP', label:'Colorado River', sub:'Alarcón by sea, August 1540', a:0.36, side:'l'},
    {t:'site', at:[-108.95,34.94], kind:'battle', c:'NT', label:'Hawikuh', sub:'Zuni pueblo stormed, July 1540', a:0.28, side:'l'},
    {t:'route', c:'SP', kind:'land', w:6, dash:true, a:0.32, b:0.42, pts:[[-108.95,34.94],[-110.3,35.8],[-112.1,36.06]]},
    {t:'site', at:[-112.1,36.06], kind:'star', c:'SP', label:'Grand Canyon', sub:'López de Cárdenas, 1540', a:0.42, side:'t'},
    {t:'route', c:'SP', kind:'land', a:0.45, b:0.52, pts:[[-108.95,34.94],[-107.6,35],[-106.6,35.3]]},
    {t:'site', at:[-106.55,35.3], kind:'battle', c:'NT', label:'Tiguex', sub:'winter 1540 to 1541, Tiguex War', a:0.52, side:'r'},
    {t:'route', c:'SP', kind:'land', a:0.57, b:0.78, pts:[[-106.6,35.3],[-104.5,35],[-102.5,34.6],[-101,34.6],[-100,36.5],[-98.6,38.3]]},
    {t:'text', at:[-102.4,32.9], txt:'LLANO ESTACADO', s:22, a:0.62, ls:8, c:'INK'},
    {t:'site', at:[-98.2,38.35], kind:'dot', c:'NT', label:'Quivira, 1541', sub:'Wichita villages, no gold', a:0.78, side:'r'},
    {t:'route', c:'SP', kind:'land', w:5, dash:true, a:0.86, b:0.98, pts:[[-98.6,38.3],[-102,36.5],[-106.6,35.3],[-109.5,31],[-107.4,24.8]]}
  ],
  narr:"That same year, a second Spanish army marched north from Mexico. Francisco Vázquez de Coronado was chasing rumors of the Seven Cities of Cíbola, said to be built of gold. What he found at Hawikuh was a Zuni pueblo of stone and mud, which his men stormed in July 1540. A detachment under García López de Cárdenas, led by Hopi guides, became the first Europeans to see the Grand Canyon. Coronado wintered on the Rio Grande, where the Tiguex War left Pueblo towns burned. Then he struck east across the endless grasslands to Quivira, in what is now Kansas, and found only the grass-house villages of the Wichita. In 1542, he returned to Mexico empty-handed." },

{ id:'cabrillo', title:'Cabrillo', date:'1542', where:'Alta California',
  cam:[[0.1,-111,26.5,1.0],[1,-119,34.3,1.7]],
  items:[
    {t:'route', c:'SP', kind:'sea', a:0.08, b:0.5, pts:[[-104.7,19.2],[-109.5,22.7],[-112.5,25.5],[-114.6,28],[-116.6,31.7],[-117.2,32.68]]},
    {t:'site', at:[-104.7,19.2], kind:'dot', c:'SP', label:'Navidad', sub:'June 1542', a:0.06, side:'r'},
    {t:'site', at:[-117.2,32.7], kind:'star', c:'SP', label:'San Diego Bay', sub:'28 September 1542', a:0.5, side:'r'},
    {t:'route', c:'SP', kind:'sea', a:0.55, b:0.82, pts:[[-117.2,32.68],[-118.5,33.7],[-119.7,34.2],[-120.7,34.45],[-121.95,36.5],[-122.95,37.95]]},
    {t:'site', at:[-120.4,34.03], kind:'dot', c:'SP', label:'Channel Islands', sub:'Cabrillo dies, January 1543', a:0.86, side:'b'},
    {t:'text', at:[-122.5,31.5], txt:'PACIFIC OCEAN', s:28, a:0.1, ls:12, c:'SEA'}
  ],
  narr:"On the Pacific, Juan Rodríguez Cabrillo sailed north from Mexico with three ships. On September 28, 1542, he entered San Diego Bay, the first European to reach the coast of what is now California. He traded with the Chumash along the Santa Barbara Channel and pushed north, perhaps as far as Point Reyes, before winter storms turned him back. Injured in a fall, Cabrillo died on the Channel Islands in January 1543." },

{ id:'caroline', title:'Fort Caroline and St. Augustine', date:'1564 – 1565', where:'Northeast Florida',
  cam:[[0.08,-81.2,29.7,4],[0.2,-81.0,29.52,9],[1,-81.0,29.5,9.4]],
  items:[
    {t:'text', at:[-82.35,29.6], txt:'TIMUCUA', s:26, a:0.05, ls:10, c:'NT'},
    {t:'river', pts:[[-81.4,30.4],[-81.55,30.36],[-81.66,30.31],[-81.68,30.1],[-81.62,29.85],[-81.63,29.62],[-81.58,29.4],[-81.6,29.25],[-81.45,29.0],[-81.25,28.75],[-80.95,28.35]], a:0.04},
    {t:'text', at:[-82.0,29.15], txt:'St. Johns River', s:20, a:0.08, italic:true, c:'INK'},
    {t:'site', at:[-81.5,30.39], kind:'fort', c:'FR', label:'Fort Caroline', sub:'Huguenot colony, 1564', a:0.05, side:'t'},
    {t:'route', c:'SP', kind:'sea', a:0.12, b:0.19, pts:[[-79.9,29.7],[-80.6,29.85],[-81.25,29.9]]},
    {t:'site', at:[-81.31,29.9], kind:'fort', c:'SP', label:'St. Augustine', sub:'founded 8 September 1565', a:0.19, side:'l'},
    {t:'route', c:'FR', kind:'sea', a:0.24, b:0.42, pts:[[-81.36,30.4],[-80.98,30.15],[-80.85,29.85],[-80.72,29.3],[-80.55,28.62]]},
    {t:'text', at:[-80.1,30.25], txt:'Ribault sails to strike first', s:22, a:0.26, italic:true, c:'FR'},
    {t:'storm', at:[-80.45,29.1], r:120, a:0.3, e:0.5},
    {t:'site', at:[-80.55,28.6], kind:'battle', c:'FR', label:'French fleet wrecked', sub:'hurricane, September 1565', a:0.43, side:'l'},
    {t:'route', c:'SP', kind:'land', a:0.47, b:0.58, pts:[[-81.33,29.94],[-81.45,30.12],[-81.49,30.33]]},
    {t:'text', at:[-82.45,30.12], txt:'Menéndez marches through the storm', s:22, a:0.48, italic:true, c:'SP'},
    {t:'clash', at:[-81.5,30.39], a:0.58},
    {t:'fire', at:[-81.5,30.39], a:0.59, e:0.74},
    {t:'text', at:[-79.95,30.42], txt:'Fort Caroline falls, 20 September', s:24, a:0.6, c:'SP'},
    {t:'route', c:'FR', kind:'land', w:6, dash:true, a:0.7, b:0.8, pts:[[-80.58,28.68],[-80.85,29.2],[-81.2,29.67]]},
    {t:'site', at:[-81.23,29.71], kind:'battle', c:'SP', label:'Matanzas Inlet', sub:'October 1565, French castaways executed', a:0.82, side:'r'},
    {t:'text', at:[-80.2,28.9], txt:'ATLANTIC OCEAN', s:24, a:0.1, ls:10, c:'SEA'}
  ],
  narr:"In 1564, French Protestants, the Huguenots, built Fort Caroline on the St. Johns River, planting France on land Spain claimed as its own. King Philip the Second answered with Pedro Menéndez de Avilés. In September 1565, Menéndez founded St. Augustine, about forty miles to the south. The French commander, Jean Ribault, sailed to strike first, but a hurricane drove his fleet down the coast and wrecked it. Menéndez seized the moment. He marched his men north through the storm and took Fort Caroline by surprise, killing most of its defenders. Weeks later, at an inlet the Spanish named Matanzas, meaning slaughters, he executed most of the shipwrecked Frenchmen who surrendered. St. Augustine endures today, the oldest continuously inhabited European-founded city in the continental United States." },

{ id:'roanoke', title:'Roanoke, the Lost Colony', date:'1585 – 1590', where:'The Outer Banks',
  cam:[[0.08,-73.5,34.5,1.3],[0.24,-75.85,35.7,10],[1,-75.85,35.62,10.5]],
  items:[
    {t:'route', c:'EN', kind:'sea', a:0.04, b:0.22, pts:[[-62,30],[-70,33],[-75.25,35.6],[-75.65,35.88]]},
    {t:'site', at:[-75.67,35.88], kind:'fort', c:'EN', label:'Roanoke Island', sub:'colonies of 1585 and 1587', a:0.22, side:'l'},
    {t:'text', at:[-76.05,35.3], txt:'PAMLICO SOUND', s:22, a:0.2, ls:8, c:'SEA'},
    {t:'text', at:[-76.35,36.1], txt:'ALBEMARLE SOUND', s:20, a:0.2, ls:8, c:'SEA'},
    {t:'text', at:[-76.75,35.62], txt:'SECOTAN', s:24, a:0.28, ls:10, c:'NT'},
    {t:'route', c:'EN', kind:'sea', a:0.44, b:0.53, e:0.62, pts:[[-75.65,35.88],[-75.3,35.95],[-73.5,36.4],[-70,37.2]]},
    {t:'text', at:[-74.3,36.95], txt:'White sails for supplies, 1587', s:22, a:0.45, e:0.62, italic:true, c:'EN'},
    {t:'route', c:'EN', kind:'sea', a:0.62, b:0.72, pts:[[-71,34.6],[-74.2,35.2],[-75.25,35.6],[-75.65,35.88]]},
    {t:'carve', at:[-74.75,36.5], txt:'CROATOAN', a:0.74},
    {t:'route', c:'INK', kind:'land', w:5, dash:true, a:0.8, b:0.9, pts:[[-75.66,35.83],[-75.62,35.55],[-75.55,35.27]]},
    {t:'site', at:[-75.55,35.25], kind:'dot', c:'NT', label:'Croatoan Island', sub:'fate unknown', a:0.9, side:'r'},
    {t:'text', at:[-74.9,35.9], txt:'ATLANTIC OCEAN', s:22, a:0.1, ls:10, c:'SEA'}
  ],
  narr:"England's first attempts were less fortunate. Under a charter granted to Sir Walter Raleigh, colonists landed on Roanoke Island in 1585, but hunger and conflict with the Secotan sent them home within a year. In 1587, a second group of about one hundred and fifteen men, women, and children arrived under John White. His granddaughter, Virginia Dare, became the first English child born in the Americas. White sailed home for supplies, but war with Spain kept him away for three years. When he returned in 1590, the settlement was deserted. The only clue was a single word carved into a post: Croatoan. The fate of the Lost Colony remains a mystery." },

{ id:'onate', title:'Oñate and New Mexico', date:'1598 – 1610', where:'Nuevo México',
  cam:[[0.1,-105.5,30.5,1.4],[0.5,-106.4,33.5,2.6],[1,-106.6,35,3.4]],
  items:[
    {t:'route', c:'SP', kind:'land', a:0.06, b:0.4, pts:[[-105.7,26.9],[-106.1,28.6],[-106.45,31.75],[-106.9,33.2],[-106.85,34.1],[-106.6,35.1],[-106.09,36.05]]},
    {t:'text', at:[-108.3,31.9], txt:'Camino Real', s:24, a:0.2, italic:true, c:'SP'},
    {t:'site', at:[-106.09,36.05], kind:'fort', c:'SP', label:'Ohkay Owingeh', sub:'first capital, 1598', a:0.4, side:'r'},
    {t:'site', at:[-107.58,34.9], kind:'battle', c:'NT', label:'Acoma Pueblo', sub:'January 1599, revolt crushed', a:0.55, side:'l'},
    {t:'site', at:[-105.94,35.69], kind:'star', c:'SP', label:'Santa Fe', sub:'new capital, c. 1610', a:0.76, side:'r'}
  ],
  narr:"In 1598, Juan de Oñate led some five hundred colonists, soldiers, and Franciscan friars up the Rio Grande to found the colony of New Mexico. Its first capital rose beside the pueblo of Ohkay Owingeh. When the people of Acoma Pueblo resisted, Oñate's punishment was brutal. Hundreds were killed, and many survivors were sentenced to servitude, some to mutilation. Around 1610, the capital moved to a new town: Santa Fe." },

{ id:'jamestown', title:'Jamestown', date:'1607 – 1610', where:'Tsenacommacah',
  cam:[[0.06,-74.5,36.5,1.4],[0.16,-76.55,37.2,8.5],[0.6,-76.55,37.25,9],[0.74,-84,39,0.72],[1,-90,38.5,0.66]],
  items:[
    {t:'route', c:'EN', kind:'sea', a:0.12, b:0.3, e:0.68, pts:[[-70,35.5],[-75.5,36.9],[-76.0,36.93],[-76.3,37.0],[-76.6,37.1],[-76.77,37.21]]},
    {t:'site', at:[-76.0,36.93], kind:'dot', c:'EN', label:'Cape Henry', sub:'26 April 1607', a:0.22, side:'b', e:0.68},
    {t:'site', at:[-76.78,37.21], kind:'fort', c:'EN', label:'Jamestown', sub:'14 May 1607', a:0.32, side:'b'},
    {t:'site', at:[-76.67,37.42], kind:'dot', c:'NT', label:'Werowocomoco', sub:'seat of Powhatan', a:0.38, side:'r', e:0.68},
    {t:'text', at:[-75.75,38.45], txt:'CHESAPEAKE BAY', s:20, a:0.2, ls:8, c:'SEA', e:0.68},
    {t:'text', at:[-77.05,36.95], txt:'1609 to 1610: the Starving Time', s:24, a:0.5, e:0.68, italic:true, c:'EN'},
    {t:'site', at:[-71.2,46.8], kind:'fort', c:'FR', label:'Quebec', sub:'Champlain, 1608', a:0.74, side:'r'},
    {t:'route', c:'DU', kind:'sea', a:0.77, b:0.84, pts:[[-73.9,40.4],[-73.95,41.5],[-73.75,42.65]]},
    {t:'site', at:[-73.75,42.65], kind:'dot', c:'DU', label:'Hudson River', sub:'Henry Hudson for the Dutch, 1609', a:0.84, side:'r'},
    {t:'site', at:[-105.94,35.69], kind:'fort', c:'SP', label:'Santa Fe', a:0.86, side:'r'},
    {t:'site', at:[-81.31,29.9], kind:'fort', c:'SP', label:'St. Augustine', a:0.87, side:'r'},
  ],
  narr:"In May 1607, three English ships sailed into Chesapeake Bay and up a river they named for King James. On a marshy island they founded Jamestown, deep inside Tsenacommacah, the domain of the paramount chief Powhatan, who ruled more than thirty tribes. Disease, drought, and war nearly destroyed the colony. In the winter of 1609, the Starving Time, most of the settlers died. Yet Jamestown held on, the first permanent English settlement in North America. Within three years, the map had changed. The French had founded Quebec. Henry Hudson had sailed up his river for the Dutch. Spain held Florida and New Mexico. Four European powers now had footholds on the edges of a continent that still belonged, overwhelmingly, to its first nations. The contest for North America had begun." },

{ id:'next', card:{kicker:'NEXT', title:'Part Two: The Colonies Take Root', sub:'Plymouth, New Amsterdam and the Thirteen Colonies'},
  min:11, cam:[[0.4,-88,39,0.6],[1,-88,39,0.56]], items:[],
  narr:"In Part Two: the colonies take root." }
];

// Who holds what: zones that persist once claimed. from/to: [scene id, fraction].
const CLAIMS = [
  {c:'NT', label:'MISSISSIPPIAN', at:[-88.6,34.2], from:['nations',0.97], pts:[[-95,37.5],[-91,40.5],[-89,41.5],[-86.5,38.5],[-84,36.5],[-80.5,35.5],[-81,32.5],[-84,30.8],[-88,30.8],[-91.5,30.5],[-94,32],[-95.5,34.5]]},
  {c:'NT', label:'PUEBLO', at:[-108,36.1], from:['nations',0.97], pts:[[-109.5,37.8],[-105.5,37.5],[-104.8,35.5],[-106,33],[-108.8,33.8],[-111.5,35],[-111.5,36.8]]},
  {c:'NT', label:'HAUDENOSAUNEE', at:[-76.6,44.6], from:['nations',0.97], pts:[[-79.5,43.2],[-76,43.8],[-74,43.2],[-73.7,42.3],[-75.2,41.9],[-78,42],[-79.7,42.3]]},
  {c:'NT', label:'CALUSA', at:[-80.1,25.4], from:['nations',0.97], pts:[[-82.9,27.6],[-81.5,27.4],[-80.7,26],[-81.2,25.2],[-82,25.9],[-82.4,26.8]]},
  {c:'NT', label:'CHUMASH', at:[-120,36.2], from:['nations',0.97], pts:[[-121,35.2],[-119.2,35],[-118.6,34.1],[-119.6,33.9],[-120.6,34.5]]},
  {c:'NO', label:'NORSE CAMP', at:[-55.5,53], from:['norse',0.74], to:['norse',0.96], pts:[[-56.4,52.2],[-54.9,52.1],[-55.2,51.0],[-56.6,51.2]]},
  {c:'SP', label:'SPANISH ANTILLES', at:[-75,17.3], from:['columbus',0.9], pts:[[-85,22.5],[-80,23.6],[-74,21],[-68.5,20.2],[-65,18.6],[-66,17.6],[-71,17.5],[-75,19.5],[-78,19.6],[-84.9,21.6]]},
  {c:'EN', label:'ENGLISH CLAIM', at:[-60.2,52.4], from:['cabot',0.8], to:['roanoke',0.0], pts:[[-59.5,47.5],[-52.5,46.6],[-52.6,49.5],[-55.5,51.7],[-59.4,50.6]]},
  {c:'SP', label:'SPANISH FLORIDA', at:[-84.6,28.4], from:['ponce',0.45], pts:[[-87.5,30.4],[-84,31.5],[-81.3,31.8],[-80,27],[-80.3,25.2],[-81.7,25.4],[-83,29],[-85,29.7]]},
  {c:'SP', label:'SPANISH CLAIM', at:[-106,31.6], from:['coronado',0.95], pts:[[-115,32.5],[-111,37],[-104,38],[-97,38.5],[-99,34],[-104,31],[-108,30.5],[-114.8,31.8]]},
  {c:'SP', label:'ALTA CALIFORNIA', at:[-124.8,35.2], from:['cabrillo',0.9], pts:[[-117.1,32.5],[-116.5,33.5],[-119,34.9],[-121.5,37.5],[-123.3,38.4],[-123.6,37.9],[-121.9,36.4],[-120.6,34.4],[-118.4,33.6]]},
  {c:'FR', label:'FORT CAROLINE', at:[-81.6,31.1], from:['caroline',0.06], to:['caroline',0.6], pts:[[-81.9,30.7],[-81.2,30.65],[-81.25,30.15],[-81.85,30.1]]},
  {c:'EN', label:'RALEIGH’S VIRGINIA', at:[-77.2,37.6], from:['roanoke',0.25], to:['roanoke',0.78], pts:[[-77.8,37.2],[-75.6,36.9],[-75.4,35.2],[-77.2,34.9],[-77.9,35.8]]},
  {c:'SP', label:'NEW MEXICO', at:[-103.7,36.4], from:['onate',0.42], pts:[[-107.5,37],[-105.3,37],[-105.2,33],[-106.8,31.7],[-107.8,33.5]]},
  {c:'NT', label:'POWHATAN', at:[-77.3,38.0], from:['jamestown',0.1], pts:[[-77.5,38.2],[-76.4,38.1],[-75.95,37.4],[-76.0,36.9],[-76.6,36.75],[-77.4,37.1],[-77.6,37.6]]},
  {c:'EN', label:'VIRGINIA', at:[-80.6,36.4], from:['jamestown',0.34], pts:[[-77.8,38.3],[-76.8,38.3],[-75.8,38],[-75.7,37.3],[-75.8,36.6],[-76.8,36.55],[-77.8,36.6],[-77.9,37.4]]},
  {c:'FR', label:'NEW FRANCE', at:[-68.6,50.3], from:['jamestown',0.75], pts:[[-73.5,45.4],[-70.5,47.5],[-66,49.5],[-64.5,48.8],[-69.5,46.4],[-72.5,45]]},
  {c:'DU', label:'DUTCH', at:[-80.2,41.7], from:['jamestown',0.85], pts:[[-74.4,40.4],[-73.6,40.6],[-73.4,42.8],[-74,43],[-74.3,41.5]]}
];

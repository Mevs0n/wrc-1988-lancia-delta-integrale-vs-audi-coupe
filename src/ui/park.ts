/** The service park as a printed drawing in two inks: the van of the team with its awning, a rally car on stands, three mechanics. Car and van belong to no make. */
import { markup } from './dom';

/** second ink of the print: the colour of the team */
const INK: Record<string, string> = { lancia: '#b3261e', audi: '#8a6a1f', ford: '#1f4e8c', mazda: '#2a6f9e', toyota: '#a8321f', bmw: '#33589a' };
const wheel = (x: number, y: number, r = 31) => `<circle cx="${x}" cy="${y}" r="${r}" class="k"/><circle cx="${x}" cy="${y}" r="${r * .56}" class="p"/><path class="l" d="M${x} ${y - r * .5}V${y + r * .5}M${x - r * .5} ${y}H${x + r * .5}"/>`;
/** a man who stands: cap, overall in the colour of the team; arms = their path from the shoulder */
const man = (x: number, y: number, arms: string, flip = 1) => `<g transform="translate(${x} ${y}) scale(${flip} 1)"><path class="t" d="M-15 -92Q0 -101 15 -92L17 -46L14 0H3L0 -40L-4 0H-15L-17 -46Z"/><path class="k" d="M-17 0H-3V-7H-13ZM2 0H17V-3L10 -7H2Z"/><circle class="p" cx="1" cy="-111" r="11"/><path class="k" d="M-11 -113Q-9 -125 3 -124Q12 -122 12 -114H20V-111Z"/><path class="arm" d="${arms}"/></g>`;

export function park(team: string): SVGSVGElement {
  return markup(`<svg class="park" viewBox="0 0 1240 300" role="img" aria-label="Service park: a van, a car on stands and three mechanics" style="--team:${INK[team] ?? '#8a2d22'}">
<path class="l" d="M10 280H1230M60 289H330M520 291H880M960 288H1120"/>
<path class="g" d="M388 70L640 96V106L388 84Z"/><path class="l" d="M388 70L640 96V280M640 96L664 280"/>
<path class="p" d="M60 252V72Q60 58 74 58H376Q390 58 390 72V252Z"/><path class="p" d="M60 252H24Q16 252 16 242V190Q16 180 24 174L46 104Q50 92 62 92V252Z"/><path class="g" d="M31 170L50 110H88V170Z"/><path class="t" d="M16 200H390V222H16Z"/>
<path class="k" d="M210 78H330V252H210Z"/><path class="s" d="M218 118H322M218 156H322M218 194H322"/><path class="g" d="M224 98H250V118H224ZM256 90H280V118H256ZM288 102H316V118H288ZM226 136H262V156H226ZM270 140H314V156H270ZM230 172H250V194H230ZM258 166H300V194H258Z"/>
<path class="l" d="M100 92V252M100 176H112M24 236H60"/><path class="k" d="M14 240H30V254H14Z"/>${wheel(92, 250, 30)}${wheel(352, 250, 30)}
${wheel(446, 266, 14).replace(/<path.*/, '')}<path class="k" d="M418 232H474V252H418ZM418 256H474V276H418ZM422 208H470V228H422Z"/><path class="s" d="M424 242H468M424 266H468M428 218H464"/>
<path class="t" d="M690 246H742V280H690Z"/><path class="l" d="M702 246V236H730V246M690 260H742"/>
<path class="p" d="M762 226L768 186Q770 176 784 174L838 168L878 128Q884 122 896 122H1016Q1028 122 1034 130L1062 166L1080 170Q1090 172 1090 184V226Q1090 232 1082 232H1066A40 40 0 0 0 986 232H872A40 40 0 0 0 792 232H770Q762 232 762 226Z"/>
<path class="g" d="M854 166L886 134H944V166ZM954 134H1012L1036 166H954Z"/><path class="t" d="M765 198H1090V212H765Z"/><path class="l" d="M949 128V228M962 178H978M1090 148H1056L1040 134M768 184H784"/><circle class="p" cx="900" cy="200" r="17"/><path class="l" d="M894 193L900 189V211"/>
<path class="k" d="M872 280L884 234H892L904 280ZM960 280L972 234H980L992 280Z"/><path class="k" d="M826 236H838V250H826Z"/>${wheel(1026, 240)}
<g transform="translate(790 280)"><path class="t" d="M-34 -72Q-22 -84 -8 -76L4 -44L-10 -30H-38Z"/><path class="t" d="M-36 -36H-4L6 0H-8L-16 -18L-44 -14V0H-58V-26Z"/><circle class="p" cx="-10" cy="-92" r="11"/><path class="k" d="M-22 -94Q-20 -106 -8 -105Q1 -103 1 -95H9V-92Z"/><path class="arm" d="M-18 -68L6 -52L36 -40"/><path class="l" d="M34 -50V-28"/></g>
${man(580, 280, 'M-8 -84L10 -62L34 -58M6 -84L22 -66L34 -62')}${wheel(626, 224, 29)}
${man(1150, 280, 'M-6 -84L-16 -60L10 -52M8 -84L18 -62L10 -52', -1)}<path class="p" d="M1118 -0"/><path class="p" d="M1126 218H1150V242H1126Z"/><path class="l" d="M1130 225H1146M1130 231H1146"/>
</svg>`);
}

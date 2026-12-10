// /about: who runs the site, where the editor stands, and the house rules.
// ABOUT_HTML is the single copy of the text. tools/build_pages.py reads it from this file
// (between the backticks) to write the static /about page for search engines, so keep it
// a plain string: no ${...} and no backticks inside.

export const ABOUT_HTML = `
<header style="padding-top:28px">
  <div class="kicker">About · opinion page, signed</div>
  <h1 class="page-h">About <em>WV AI Hub</em></h1>
  <p class="lede"><b>The short version:</b> West Virginia is deciding, right now, how data centers, power plants and transmission lines get built here, and who pays for them. This site puts the public record in one place, with a source on every line, so you can make up your own mind.</p>
</header>
<div class="ab-grid">
<article class="ab-body">
  <p class="ab-note">This is the one page on the site written as opinion. Everywhere else, we report the record and link the source.</p>

  <h2>Why this exists</h2>
  <p>The fight over data centers and power lines in West Virginia is heated, and it isn't two-sided. Developers, utilities, landowners, county commissions, state officials, ratepayers, environmental groups and out-of-state power markets all want different things. Some of them want several things at once. It's not black and white, and anyone who tells you it is is selling something.</p>
  <p>West Virginians have a right to know what's happening in their state, to see the facts, and to form their own opinions from the best information available. That's what this site is for.</p>

  <h2>Where I stand</h2>
  <p>I work in AI, and I've been inside data centers. I'm also a bitcoiner, and in that industry I've seen both ends. Some companies were poor stewards of their communities and the environment. Others went above and beyond to accommodate their neighbors and enrich the towns they work in. So I'm not against the technology, and I'm not naive about it either.</p>
  <p><b>Good neighbors earn their welcome.</b> A company that comes here should operate in the open, be part of the community, and take real care not to harm the land and water around it. All human industry leaves a mark. Asking for reasonable safeguards isn't anti-business. It's how a company earns trust.</p>
  <p><b>Communities deserve a seat at the table.</b> People have a right to be part of any conversation about what gets built in their own back yard. HB 2014 took some of that voice away, and whenever a government tells its people they no longer get a say, it doesn't go over well, and it shouldn't. You can welcome data centers and still believe the neighbors belong in the room.</p>
  <p><b>Who pays matters.</b> I've always believed West Virginia has been taken advantage of. Our coal and our people kept the lights on in this country for 150 years, and we've rarely seen the fruit of that labor. This state carries a long history of extraction, so when an out-of-state company shows up looking to take more than it gives, it will have a fight on its hands. That's who we are. We broke away from Virginia during the Civil War rather than go along with what we believed was wrong (<a href="https://www.wvencyclopedia.org/entries/1975" target="_blank" rel="noopener">statehood, June 20, 1863</a>), and in 1921 thousands of miners marched on <a href="https://www.wvencyclopedia.org/entries/502" target="_blank" rel="noopener">Blair Mountain</a> for the right to organize. Standing up for a fair deal is in our blood.</p>
  <p>That's why I don't believe West Virginia ratepayers should carry the cost of the MARL line to move power through our state to markets beyond it. It's a hard case for supporters to make, and so far I haven't heard it made. <i>(That's my view. The full PSC record, for and against, is on the <a href="/cases">Cases page</a>.)</i></p>
  <p><b>Officials answer to the people and to the law.</b> If anyone in state or local government has crossed a line, they should answer for it through the proper channels. This site doesn't accuse anyone. It puts the record in front of you and links the source.</p>
  <p><b>AI can be part of a comeback.</b> I believe it can help bring new life to our communities, if we go in with the facts, make sensible decisions, and speak up for our own interests. That isn't a radical position. It's how citizens, communities and governments are supposed to work.</p>

  <h2>What good looks like</h2>
  <p><b>Toyota in Buffalo, Putnam County.</b> Toyota broke ground in 1996 and started production in 1998. The plant now employs about 2,077 people, Toyota calls it a $2 billion facility, and the company has given more than $11 million to local charities and schools (<a href="https://pressroom.toyota.com/facility/toyota-motor-manufacturing-west-virginia/" target="_blank" rel="noopener">Toyota</a>). In November 2025 it announced another $453 million and 80 jobs (<a href="https://governor.wv.gov/article/toyota-invests-453-million-west-virginia-adds-80-jobs-buffalo-plant" target="_blank" rel="noopener">Governor's office</a>). A big outside company came in, stayed, and became a neighbor.</p>
  <p><b>Data center money and schools in Prince William County, Virginia.</b> The county collected $280.2 million from data centers in tax year 2024, up from $166.4 million the year before (<a href="https://wtop.com/virginia/2025/03/prince-william-countys-data-center-tax-revenue-jumps-nearly-70-to-280-million/" target="_blank" rel="noopener">WTOP</a>). By county policy, 57.23% of general revenue goes to the schools (<a href="https://www.pwcva.gov/assets/2026-02/pFY27--03--Budget_Summary.pdf" target="_blank" rel="noopener">FY2027 budget summary</a>). It isn't simple there either. Supervisors moved about $50 million of surplus away from the schools (<a href="https://www.princewilliamtimes.com/localnews/county-supervisors-quietly-redirect-50-million-in-surplus-funds-from-schools/article_dc9afd8a-f630-4b11-ba20-e76b0ab38a39.html" target="_blank" rel="noopener">Prince William Times</a>), and residents say promised tax cuts never came (<a href="https://wjla.com/news/local/prince-william-county-residents-did-not-receive-tax-cuts-promised-after-data-center-revenue-supervisor-yesli-vega-september-2026" target="_blank" rel="noopener">WJLA</a>). That's the point. The deal matters.</p>

  <h2>How one person runs a news desk</h2>
  <p>I couldn't do this part-time without AI. Scripts pull the news and SEC filings, Rook drafts a daily Read, and Mercer checks it for sourcing and fairness. I review and approve every word before it goes live. <a href="/desk">How a Read gets made →</a></p>
  <p>My business runs on four words, and so does this site: <b>Educate. Disintermediate. Innovate. Build.</b> Give people the facts. Cut out the middlemen between citizens and the public record. Use new tools to do it. Build something useful. I hope AI can level the playing field for regular citizens, and this site is my attempt to show it.</p>
  <p class="ab-sign">Rick Thomas, M<span class="slash">Ø</span>NTAN1 · <a href="/contact">Contact</a> · <a href="/receipts">Corrections and method</a></p>
</article>
<aside class="ab-side">
  <div class="side-box act" id="stake">
    <h4>My stake, in plain view</h4>
    <ul class="ab-list">
      <li><b>I work in the AI industry.</b></li>
      <li><b>I'm a bitcoiner.</b></li>
      <li><b>I own land in the proposed path of the MARL line.</b> I've filed a letter of protest with the PSC in that case, and I have not given surveyors permission to enter my land. If you have a stake, learn your rights as a landowner and a ratepayer, and talk to a lawyer about them.</li>
      <li><b>Our AI runs on Claude, made by Anthropic,</b> which is the anchor tenant at the <a href="/projects/monarch">Monarch project</a>. Every Read and episode that touches Monarch says so.</li>
    </ul>
    <p class="ab-small">Knowing all that, judge the site by its sources. Every claim links to one, and anything we couldn't confirm is marked ⚠ Verify.</p>
  </div>
  <div class="side-box" id="ai">
    <h4>AI disclosure</h4>
    <ul class="ab-list">
      <li><b>Rook Calloway is an AI persona with a synthetic voice.</b> So are Declan Cross, Mercer Lang and Piper Combs, our internal research team.</li>
      <li><b>A human editor approves every Read and every podcast episode</b> before it goes out.</li>
      <li>Each episode's show notes and page carry its full disclosures.</li>
    </ul>
  </div>
  <div class="side-box" id="house-rules">
    <h4>House rules</h4>
    <p class="ab-small">These apply to every page and every Rook's Read.</p>
    <ol class="ab-rules">
      <li><b>Try to stay calm.</b> This is a heated, many-sided fight, and we say so plainly. Our own headings, labels and summaries stay calm and civic. We report the heat; we don't add to it.</li>
      <li><b>Facts first, opinion labelled.</b> Opinion appears only on this page and in Rook's Read, and it's always marked as opinion.</li>
      <li><b>No accusations without an official finding.</b> We report what a filing, a ruling or an agency says, link it, and stop there.</li>
      <li><b>Every side gets its strongest version.</b> Supporters' letters, company statements and opponents' petitions get the same care.</li>
      <li><b>Show the deal, not just the dispute.</b> Taxes, jobs, rates, water, land and safeguards: what a community gets and what it gives.</li>
      <li><b>Disclose our stake</b> wherever it touches a story.</li>
      <li><b>Your rights, your call.</b> We explain how to attend, comment, file or protest. We don't tell anyone what to think.</li>
      <li><b>Educate, Disintermediate, Innovate, Build.</b> If a page doesn't do at least one, it doesn't belong here.</li>
    </ol>
  </div>
</aside>
</div>
`;

export function about(main) {
  main.innerHTML = `<div class="wrap">${ABOUT_HTML}</div>`;
  return 'About';
}

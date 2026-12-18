---
layout: page
title: Speaking
description: "Nadir Mohamed's page for event organisers: a short bio to copy, the talks he gives, and the talks he has given."
permalink: /speaking/
image: /assets/img/talks/nadir-mohamed-build-it-summit-keynote.jpg
---

This page is for people who organise events. It has a short bio you can copy as it is, the talks I give now, and the talks I have given. To ask me to speak, write to me on [LinkedIn](https://www.linkedin.com/in/nadosaurusrex). Views in my talks, as everywhere on this site, are my own.

<figure class="talk-photo">
  <img src="{{ '/assets/img/talks/nadir-mohamed-build-it-summit-keynote.jpg' | relative_url }}" width="1456" height="819" alt="Nadir Mohamed on stage at Build It Summit in Paris, giving the keynote An always-on agent is asleep most of the time">
  <figcaption>Build It Summit, CNIT Paris La Défense. Photo by <a href="https://www.linkedin.com/posts/jeanne-sauron_ravie-davoir-pu-assister-%C3%A0-fost-paris-cette-ugcPost-7534430515576168448-Luw0/">Jeanne Sauron</a>.</figcaption>
</figure>

## Bio

### Short, about 50 words
{: .bio-label}

<div class="bio-copy" markdown="1">
Nadir Mohamed is a Member of Technical Staff in Applied AI at Anthropic, based in London. He is from Milan and trained as an aerospace engineer. He writes Access, essays on who gets a way in when AI arrives, at nadirmohamed.com. Views are his own.
</div>

### Longer, about 100 words
{: .bio-label}

<div class="bio-copy" markdown="1">
Nadir Mohamed is a Member of Technical Staff in Applied AI at Anthropic in London, where he helps companies build with Claude. He is from Milan, trained as an aerospace engineer, and lived in Dublin and Paris before London. Before Anthropic he was at Stripe, Salesforce and Microsoft, building AI tools that people inside those companies used every day. He writes Access, essays on who gets a way in when AI arrives, at nadirmohamed.com. In December 2026 he gave the keynote "An always-on agent is asleep most of the time" at Build It Summit in Paris. Views are his own.
</div>

## Talks I give

### An always-on agent is asleep most of the time

An agent can be available all day without running its model all day. This talk is about what sits around the model: what wakes the agent up, what it remembers between one run and the next, what it is allowed to touch, and how its work gets back to the person who asked for it. I first gave it as the keynote at [Build It Summit in Paris]({{ '/talks/always-on-agent/' | relative_url }}).

### We have the tools. Who gets handed them?

AI is now on the phone most people already own, it answers in their language, and the basic version costs nothing. Yet the same people are left out as before, for the same reasons. The part that isn't done is handing it over: someone you trust sits next to you and stays while you try it on your own problem. The talk ends with one small practice to try the week after. It comes from my essay [Distribution, not invention.]({{ '/p/distribution-not-invention/' | relative_url }})

## Past talks

<ul class="plain-list talk-history">
  <li>
    <div class="post-list-main">
      <a class="post-link" href="{{ '/talks/always-on-agent/' | relative_url }}">
        <span class="post-list-title">An always-on agent is asleep most of the time</span>
        <span class="post-list-sub">Keynote, Build It Summit, Paris</span>
      </a>
    </div>
    <span class="plain-list-meta">3 Dec 2026</span>
  </li>
  <li>
    <div class="post-list-main">
      <a class="post-link" href="https://www.nnit.com/insights/online-events/webinar-scaling-ai-means-changing-the-process-with-nnit-and-anthropic">
        <span class="post-list-title">Scaling AI means changing the process</span>
        <span class="post-list-sub">Webinar with NNIT, online</span>
      </a>
    </div>
    <span class="plain-list-meta">18 Nov 2026</span>
  </li>
</ul>

{%- comment -%}
  Structured data for this page. Pull request 8 (not merged when this page was
  written) adds one site-wide graph with the Person under the id
  https://nadirmohamed.com/#person and sets site.person in _config.yml. Until that
  is merged, this block describes the page as a profile of that same Person, with
  the same id and the same sameAs links. Once site.person exists, this block writes
  nothing, so the page never carries two descriptions of the Person.
{%- endcomment -%}
{%- unless site.person %}
{%- assign home = '/' | absolute_url %}
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "ProfilePage",
  "@id": {{ page.url | absolute_url | append: '#webpage' | jsonify }},
  "url": {{ page.url | absolute_url | jsonify }},
  "name": {{ page.title | append: ' | ' | append: site.title | jsonify }},
  "description": {{ page.description | jsonify }},
  "inLanguage": "en",
  "mainEntity": {
    "@type": "Person",
    "@id": {{ home | append: '#person' | jsonify }},
    "name": {{ site.social.name | default: site.author | jsonify }},
    "url": {{ home | jsonify }},
    "sameAs": {{ site.social.links | jsonify }}
  }
}
</script>
{%- endunless %}

\version "2.24.3"
\language "english"
\include "articulate.ly"

#(set-global-staff-size 18)

\header {
  title = "Dom Afonso Goes Home"
  subtitle = "for piano, after “The Grandchildren” by D. João da Câmara"
  composer = "Claude (Fable 5.2), an AI model"
  opus = "December 24, 2026"
  % The line at the foot of the page takes up no room, so that it does not move the music.
  tagline = \markup \with-dimensions-from \null \center-align \lower #2 \fontsize #-3 "bycourier.org | CC BY 4.0"
}

\paper {
  #(set-paper-size "letter")
  top-margin = 14\mm
  bottom-margin = 14\mm
  left-margin = 16\mm
  right-margin = 16\mm
  system-system-spacing.basic-distance = #14
  ragged-last-bottom = ##t
}

% Right hand
upper = {
  \clef treble
  % On the stage: the tragedy of Ines de Castro, played with a mind elsewhere
  \key d \minor
  \time 4/4
  \tempo "Grave, with mock solemnity" 4 = 54
  <d' f' a'>4..\f^\markup \italic "On the stage" <d' f' a'>16 <cs' e' a'>2 |
  <d' f' a'>4.. <f' a' d''>16 <e' g' bf'>2 |
  <e' g' cs''>4.. <e' g' cs''>16 <d' f' a' d''>4 <d' f' a'>4 |
  <d' f' bf'>2 <cs' e' a'>2\fermata |
  \bar "||"
  \break
  % The garret: the soup, the lamp, the children
  \key d \major
  \time 6/8
  \tempo "Andantino" 4. = 58
  fs'4\p(^\markup \italic "The garret" a'8 d''4 a'8 |
  b'4 a'8 fs'4.) |
  g'4( b'8 a'4 fs'8 |
  e'4.~ e'4) r8 |
  \break
  fs'4( a'8 d''4 fs''8 |
  e''4 d''8 b'4.) |
  a'4( g'8 fs'4 e'8 |
  d'4.~ d'4) r8 |
  \break
  % The rain from the roof spouts
  a''8-.\pp^\markup \italic "The rain from the roof spouts" a''-. a''-. a''-. a''-. a''-. |
  g''8-. g''-. g''-. g''-. g''-. g''-. |
  fs''8-. fs''-. fs''-. fs''-. fs''-. fs''-. |
  e''8-. e''-. e''-. <cs'' e''>4.\fermata |
  \break
  % The garret again: the second phrase of the tune with a second voice under it
  <d' fs'>4\mp(^\markup \italic "The garret again" <fs' a'>8 <a' d''>4 <d'' fs''>8 |
  <b' e''>4 <b' d''>8 <g' b'>4.) |
  <fs' a'>4( <e' g'>8 <d' fs'>4 <cs' e'>8 |
  d'4.~ d'4) r8 |
  \bar "||"
  % The stage again, cut short
  \key d \minor
  \time 4/4
  \tempo "Tempo I" 4 = 54
  <d' f' a'>4..\f^\markup \italic "On the stage again" <d' f' a'>16 <cs' e' a'>2 |
  <d' f' bf'>2 <cs' e' a'>4 r4 |
  \bar "||"
  \break
  % Up the stairs four at a time, and the family singing
  \key d \major
  \time 2/4
  \tempo "Presto" 4 = 152
  d'16\ff^\markup \italic "Up the stairs, four at a time" e' fs' g' a' b' cs'' d'' |
  e''16 fs'' g'' a'' b'' cs''' d'''8 |
  <fs'' a'' d'''>4->^\markup \italic "“Tching! Tching!”" r4 |
  <fs'' a'' d'''>4-> r4 |
  <a' d''>16^\markup \italic "“Taratatching!”" <a' d''> <a' d''>8 <fs'' a'' d'''>4-> |
  <a' d''>16 <a' d''> <a' d''>8 <fs'' a'' d'''>4-> |
  <d'' fs'' a'' d'''>2\fermata |
  \bar "|."
}

% Left hand
lower = {
  \clef bass
  \key d \minor
  \time 4/4
  <d, d>4.. d16 <a,, a,>2 |
  <d, d>4.. d16 <g,, g,>2 |
  <a,, a,>4.. a,16 <d, d>4 <d, d>4 |
  <g,, g,>2 <a,, a,>2\fermata |
  \key d \major
  \time 6/8
  d8 <fs a> <fs a> d <fs a> <fs a> |
  d8 <fs a> <fs a> d <fs a> <fs a> |
  g,8 <d g> <d g> fs, <d a> <d a> |
  a,8 <e g> <e g> a, <e g> r |
  d8 <fs a> <fs a> d <fs a> <fs a> |
  g,8 <d g> <d g> g, <d g> <d g> |
  a,8 <e g> <e g> a, <e a> <g cs'> |
  d8 <fs a> <fs a> d4. |
  fs4\mp( a8 b4 d'8) |
  g4( b8 d'4 b8) |
  a4( d'8 fs'4 d'8) |
  <a, e g>4.~ <a, e g>4.\fermata |
  d8 <fs a> <fs a> d <fs a> <fs a> |
  g,8 <d g> <d g> g, <d g> <d g> |
  a,8 <e a> <e a> a, <e a> g |
  d8 <fs a> <fs a> d4. |
  \key d \minor
  \time 4/4
  <d, d>4.. d16 <a,, a,>2 |
  <g,, g,>2 <a,, a,>4 r4 |
  \key d \major
  \time 2/4
  <d, d>4 r4 |
  <a,, a,>4 r4 |
  <d, a, d>4 r4 |
  <d, a, d>4 r4 |
  a,16 a, a,8 <d, d>4 |
  a,16 a, a,8 <d, d>4 |
  <d,, d,>2\fermata |
}

% Loudness of the left hand in the sounding version only: where it accompanies,
% it is one level under the right hand. Bars 13 to 16 are left out because the
% printed mp in the left hand covers them.
lowerLoudness = {
  s1*4\f
  s2.*8\pp
  s2.*4
  s2.*4\p
  s1*2\f
  s2*7\ff
}

\score {
  \new PianoStaff <<
    \new Staff = "upper" \upper
    \new Staff = "lower" \lower
  >>
  \layout { }
}

% The same music for sound: staccato is shortened; fermatas are lengthened later by synth.py
\score {
  \articulate \new PianoStaff <<
    \new Staff = "upper" \upper
    \new Staff = "lower" \new Voice << \lower \lowerLoudness >>
  >>
  \midi { }
}

# Beamer Presentations Guide (Part 2: Charts, Handouts, Notes, Bibliography & Advanced Tips)

Continued from [beamer-guide.md](beamer-guide.md) (Sections 1–6).

## 7. Charts and Diagrams in Beamer

### PGFPlots for Charts

```latex
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}

\begin{frame}{Performance Comparison}
\begin{center}
\begin{tikzpicture}
  \begin{axis}[
    width=0.8\textwidth,
    height=0.6\textwidth,
    xlabel={Dataset Size},
    ylabel={Time (seconds)},
    legend pos=north west,
    grid=major
  ]
  \addplot coordinates {
    (100, 0.5) (200, 1.2) (500, 3.1) (1000, 7.5)
  };
  \addplot coordinates {
    (100, 0.8) (200, 2.1) (500, 5.8) (1000, 13.2)
  };
  \legend{Algorithm A, Algorithm B}
  \end{axis}
\end{tikzpicture}
\end{center}
\end{frame}
```

### Bar Chart

```latex
\begin{frame}{Survey Results}
\begin{center}
\begin{tikzpicture}
  \begin{axis}[
    ybar,
    width=0.8\textwidth,
    height=0.6\textwidth,
    symbolic x coords={Method A, Method B, Method C, Method D},
    xtick=data,
    ylabel={Accuracy (\%)},
    ymin=0, ymax=100,
    nodes near coords,
    enlargelimits=0.15
  ]
  \addplot coordinates {
    (Method A, 87) (Method B, 92) (Method C, 78) (Method D, 95)
  };
  \end{axis}
\end{tikzpicture}
\end{center}
\end{frame}
```

### Pie Chart

```latex
\usepackage{pgf-pie}

\begin{frame}{Distribution}
\begin{center}
\begin{tikzpicture}
  \pie[radius=2]{
    45/Category A,
    30/Category B,
    15/Category C,
    10/Category D
  }
\end{tikzpicture}
\end{center}
\end{frame}
```

### TikZ Diagrams

```latex
\begin{frame}{System Architecture}
\begin{center}
\begin{tikzpicture}[
  node distance=2cm,
  block/.style={rectangle, draw, fill=blue!20, text width=2cm, text centered, rounded corners, minimum height=1cm}
]
  \node[block] (input) {Input Layer};
  \node[block, right of=input] (hidden) {Hidden Layer};
  \node[block, right of=hidden] (output) {Output Layer};

  \draw[->, thick] (input) -- (hidden);
  \draw[->, thick] (hidden) -- (output);
\end{tikzpicture}
\end{center}
\end{frame}
```

### Flowchart

```latex
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows, positioning}

\tikzstyle{startstop} = [rectangle, rounded corners, minimum width=3cm, minimum height=1cm, text centered, draw=black, fill=red!30]
\tikzstyle{process} = [rectangle, minimum width=3cm, minimum height=1cm, text centered, draw=black, fill=blue!30]
\tikzstyle{decision} = [diamond, minimum width=3cm, minimum height=1cm, text centered, draw=black, fill=green!30]
\tikzstyle{arrow} = [thick,->,>=stealth]

\begin{frame}{Algorithm Flow}
\begin{center}
\begin{tikzpicture}[node distance=2cm]
  \node (start) [startstop] {Start};
  \node (process1) [process, below of=start] {Initialize};
  \node (decision1) [decision, below of=process1, yshift=-1cm] {Converged?};
  \node (process2) [process, below of=decision1, yshift=-1cm] {Update};
  \node (stop) [startstop, right of=decision1, xshift=3cm] {Stop};

  \draw [arrow] (start) -- (process1);
  \draw [arrow] (process1) -- (decision1);
  \draw [arrow] (decision1) -- node[anchor=east] {no} (process2);
  \draw [arrow] (process2) -- ++(-3,0) |- (process1);
  \draw [arrow] (decision1) -- node[anchor=south] {yes} (stop);
\end{tikzpicture}
\end{center}
\end{frame}
```

### Including External Images/PDFs

```latex
\begin{frame}{External Graphics}
  \begin{center}
    % PNG/JPG
    \includegraphics[width=0.7\textwidth]{diagram.png}

    % PDF (specific page)
    \includegraphics[page=3, width=0.7\textwidth]{document.pdf}
  \end{center}
\end{frame}
```

### Resizing Charts

```latex
\begin{frame}{Large Chart}
  \resizebox{\textwidth}{!}{
    \begin{tikzpicture}
      % Your complex chart here
    \end{tikzpicture}
  }
\end{frame}
```

---

## 8. Handout Generation

### Basic Handout Mode

Compile presentation without overlays for printing:

```latex
% Handout mode (removes all overlays)
\documentclass[handout]{beamer}

% Rest of document unchanged
```

This creates a PDF with one page per frame (overlays merged).

### N-up Handouts (Multiple Slides Per Page)

```latex
\documentclass[handout]{beamer}
\usepackage{pgfpages}

% 2 slides per page
\pgfpagesuselayout{2 on 1}[a4paper,border shrink=5mm]

% 4 slides per page
\pgfpagesuselayout{4 on 1}[a4paper,landscape,border shrink=5mm]

% 6 slides per page
\pgfpagesuselayout{6 on 1}[a4paper,border shrink=5mm]

% 8 slides per page
\pgfpagesuselayout{8 on 1}[a4paper,border shrink=5mm]
```

### Handout with Notes

```latex
\documentclass[handout]{beamer}
\usepackage{pgfpages}

% Slides with note space
\pgfpagesuselayout{2 on 1 with notes}[a4paper,border shrink=5mm]
```

### Separate Presentation and Handout Builds

Use conditional compilation:

```latex
% presentation.tex
\documentclass[aspectratio=169]{beamer}
\input{content.tex}

% handout.tex
\documentclass[handout]{beamer}
\usepackage{pgfpages}
\pgfpagesuselayout{4 on 1}[a4paper,landscape,border shrink=5mm]
\input{content.tex}
```

### Handout-Only Content

Show content only in handout mode:

```latex
\begin{frame}{Summary}
  Presentation content here.

  \mode<handout>{
    \vspace{1em}
    \textbf{Additional notes for handout:}
    \begin{itemize}
      \item Extra detail 1
      \item Extra detail 2
    \end{itemize}
  }
\end{frame}
```

---

## 9. Presenter Notes

### Basic Notes

Add speaker notes that appear in presenter mode:

```latex
\begin{frame}{Introduction}
  Content visible to audience
  \note{
    - Remember to introduce yourself
    - Mention the three main goals
    - Ask if there are questions
  }
\end{frame}
```

### Dual-Screen Presenter Mode

Enable notes on a second screen:

```latex
% In preamble:
\usepackage{pgfpages}
\setbeameroption{show notes on second screen=right}

\begin{document}
\begin{frame}{Slide Title}
  Slide content
  \note{Speaker notes for this slide}
\end{frame}
```

Options:
- `show notes on second screen=right`
- `show notes on second screen=left`
- `show notes on second screen=bottom`

### Notes with Itemization

```latex
\begin{frame}{Complex Topic}
  Main slide content

  \note{
    \textbf{Key talking points:}
    \begin{itemize}
      \item Point 1: Explain the background
      \item Point 2: Show the connection to previous slide
      \item Point 3: Mention the upcoming demo
    \end{itemize}

    \textbf{Timing:} 3-4 minutes
  }
\end{frame}
```

### Notes Only Pages

Create notes-only pages (no slide content):

```latex
\note{
  \textbf{Transition notes:}

  Now we're moving from theory to practical examples.
  Take a moment to ask if anyone has questions before proceeding.
}
```

---

## 10. Beamer + Bibliography

### Basic Bibliography

```latex
\begin{frame}[allowframebreaks]{References}
  \bibliographystyle{plain}
  \bibliography{references}
\end{frame}
```

The `allowframebreaks` option automatically splits long bibliographies across multiple slides.

### BibLaTeX with Beamer

```latex
\usepackage[backend=biber, style=authoryear]{biblatex}
\addbibresource{references.bib}

% In document:
\begin{frame}[allowframebreaks]{References}
  \printbibliography
\end{frame}
```

### Citing in Frames

```latex
\begin{frame}{Previous Work}
  Smith showed that algorithm A outperforms B \cite{smith2020}.

  More recent work \cite{jones2021, doe2022} confirms these findings.
\end{frame}
```

### Footcite (Footnote Citations)

Citations in footnotes on each slide:

```latex
\begin{frame}{Literature Review}
  The original algorithm was developed by Smith\footcite{smith2020}.

  Later improvements\footcite{jones2021} increased efficiency by 40\%.

  Recent work\footcite{doe2022} extends this to parallel systems.
\end{frame}
```

### Custom Bibliography Style

```latex
\usepackage[backend=biber, style=authoryear, maxnames=2]{biblatex}

% Customize appearance
\setbeamertemplate{bibliography item}{\insertbiblabel}
\setbeamerfont{bibliography item}{size=\footnotesize}
\setbeamerfont{bibliography entry author}{size=\footnotesize}
\setbeamerfont{bibliography entry title}{size=\footnotesize}
\setbeamerfont{bibliography entry location}{size=\footnotesize}
\setbeamerfont{bibliography entry note}{size=\footnotesize}
```

### Splitting Bibliography by Topic

```latex
\begin{frame}[allowframebreaks]{Theoretical Work}
  \printbibliography[keyword=theory]
\end{frame}

\begin{frame}[allowframebreaks]{Experimental Work}
  \printbibliography[keyword=experimental]
\end{frame}
```

---

## 11. Advanced Tips

### Appendix and Backup Slides

Create slides that don't count toward total slide count:

```latex
\appendix

\begin{frame}[noframenumbering]{Backup: Extra Details}
  Additional information not in main presentation
\end{frame}

\begin{frame}[noframenumbering]{Backup: Technical Specifications}
  Detailed specifications
\end{frame}
```

Or use custom commands:

```latex
% In preamble:
\newcommand{\backupbegin}{
   \newcounter{finalframe}
   \setcounter{finalframe}{\value{framenumber}}
}
\newcommand{\backupend}{
   \setcounter{framenumber}{\value{finalframe}}
}

% In document:
% ... main slides ...

\backupbegin

\begin{frame}{Backup Slide}
  Extra content
\end{frame}

\backupend
```

### Custom Footline with Slide Numbers

```latex
\setbeamertemplate{footline}{
  \leavevmode%
  \hbox{%
    \begin{beamercolorbox}[wd=.33\paperwidth,ht=2.25ex,dp=1ex,center]{author in head/foot}%
      \usebeamerfont{author in head/foot}\insertshortauthor
    \end{beamercolorbox}%
    \begin{beamercolorbox}[wd=.34\paperwidth,ht=2.25ex,dp=1ex,center]{title in head/foot}%
      \usebeamerfont{title in head/foot}\insertshorttitle
    \end{beamercolorbox}%
    \begin{beamercolorbox}[wd=.33\paperwidth,ht=2.25ex,dp=1ex,right]{date in head/foot}%
      \usebeamerfont{date in head/foot}\insertshortdate{}\hspace*{2em}
      \insertframenumber{} / \inserttotalframenumber\hspace*{2ex}
    \end{beamercolorbox}
  }%
  \vskip0pt%
}
```

### Logo in Corner

```latex
% In preamble:
\logo{\includegraphics[height=0.8cm]{logo.png}}

% Or position manually:
\addtobeamertemplate{frametitle}{}{%
  \begin{tikzpicture}[remember picture,overlay]
    \node[anchor=north east,yshift=-2pt] at (current page.north east) {\includegraphics[height=0.8cm]{logo.png}};
  \end{tikzpicture}
}
```

### Progress Bar

Add a progress bar at the top of each slide:

```latex
\usepackage{tikz}

\addtobeamertemplate{frametitle}{}{%
  \begin{tikzpicture}[remember picture,overlay]
    \fill[blue!30] (current page.north west) rectangle ([yshift=-0.5cm]current page.north east);
    \fill[blue!70] (current page.north west) rectangle ([yshift=-0.5cm,xshift=\paperwidth*\insertframenumber/\inserttotalframenumber]current page.north west);
  \end{tikzpicture}
}
```

### Section Slides

Automatically insert section title slides:

```latex
\AtBeginSection[]{
  \begin{frame}
    \vfill
    \centering
    \begin{beamercolorbox}[sep=8pt,center,shadow=true,rounded=true]{title}
      \usebeamerfont{title}\insertsectionhead\par%
    \end{beamercolorbox}
    \vfill
  \end{frame}
}
```

### Aspect Ratio Comparison

```latex
% 4:3 traditional (1.33:1)
\documentclass{beamer}

% 16:9 widescreen (1.78:1) - RECOMMENDED
\documentclass[aspectratio=169]{beamer}

% 16:10 widescreen (1.60:1)
\documentclass[aspectratio=1610]{beamer}

% 14:9 semi-wide (1.56:1)
\documentclass[aspectratio=149]{beamer}

% 5:4 (1.25:1)
\documentclass[aspectratio=54]{beamer}
```

**Recommendation:** Use 16:9 for modern projectors and screens.

### Remove Navigation Symbols

```latex
% Completely remove navigation symbols
\setbeamertemplate{navigation symbols}{}

% Or show only specific symbols
\setbeamertemplate{navigation symbols}{
  \insertframenavigationsymbol
  \insertbackfindforwardnavigationsymbol
}
```

### Custom Bullet Points

```latex
% Triangle bullets
\setbeamertemplate{itemize items}[triangle]

% Circle bullets
\setbeamertemplate{itemize items}[circle]

% Ball bullets
\setbeamertemplate{itemize items}[ball]

% Custom symbol
\setbeamertemplate{itemize items}{\textbullet}

% Different symbols per level
\setbeamertemplate{itemize item}{\textbullet}
\setbeamertemplate{itemize subitem}{\textendash}
\setbeamertemplate{itemize subsubitem}{\textasteriskcentered}
```

---

## 12. Complete Example Presentation

Here's a full working presentation demonstrating key features:

```latex
\documentclass[aspectratio=169]{beamer}

% Theme and colors
\usetheme{Madrid}
\usecolortheme{whale}

% Packages
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{minted}
\usepackage{tikz}
\usepackage{pgfplots}
\pgfplotsset{compat=1.18}

% Custom colors
\definecolor{myblue}{RGB}{0,102,153}
\setbeamercolor{frametitle}{bg=myblue,fg=white}
\setbeamercolor{title}{fg=myblue}

% Remove navigation symbols
\setbeamertemplate{navigation symbols}{}

% Metadata
\title{Introduction to Machine Learning}
\subtitle{A Practical Overview}
\author{Dr. Jane Smith}
\institute{University of Example}
\date{February 17, 2026}

\begin{document}

% Title slide
\begin{frame}
  \titlepage
\end{frame}

% Outline
\begin{frame}{Outline}
  \tableofcontents
\end{frame}

% Section 1
\section{Introduction}

\begin{frame}{What is Machine Learning?}
  \begin{definition}
    Machine Learning is the study of algorithms that improve automatically through experience.
  \end{definition}

  \pause

  \textbf{Key characteristics:}
  \begin{itemize}[<+->]
    \item Learn from data
    \item Improve over time
    \item Make predictions
    \item Adapt to new situations
  \end{itemize}
\end{frame}

\begin{frame}{Types of Learning}
\begin{columns}

\begin{column}{0.5\textwidth}
  \begin{block}{Supervised Learning}
    \begin{itemize}
      \item Labeled data
      \item Classification
      \item Regression
    \end{itemize}
  \end{block}

  \begin{exampleblock}{Example}
    Email spam detection
  \end{exampleblock}
\end{column}

\begin{column}{0.5\textwidth}
  \begin{block}{Unsupervised Learning}
    \begin{itemize}
      \item Unlabeled data
      \item Clustering
      \item Dimensionality reduction
    \end{itemize}
  \end{block}

  \begin{exampleblock}{Example}
    Customer segmentation
  \end{exampleblock}
\end{column}

\end{columns}
\end{frame}

% Section 2
\section{Mathematical Foundations}

\begin{frame}{Linear Regression}
  The goal is to find the best-fit line:

  \begin{equation}
    y = \beta_0 + \beta_1 x + \epsilon
  \end{equation}

  \pause

  We minimize the sum of squared errors:

  \begin{equation}
    \text{SSE} = \sum_{i=1}^{n} (y_i - \hat{y}_i)^2
  \end{equation}

  \pause

  The solution is:
  \begin{equation}
    \hat{\beta} = (X^T X)^{-1} X^T y
  \end{equation}
\end{frame}

% Section 3
\section{Implementation}

\begin{frame}[fragile]{Python Implementation}
\begin{minted}[fontsize=\small]{python}
import numpy as np
from sklearn.linear_model import LinearRegression

# Training data
X = np.array([[1], [2], [3], [4], [5]])
y = np.array([2, 4, 5, 4, 5])

# Create and train model
model = LinearRegression()
model.fit(X, y)

# Make predictions
predictions = model.predict([[6], [7]])
print(predictions)
\end{minted}
\end{frame}

% Section 4
\section{Results}

\begin{frame}{Performance Comparison}
\begin{center}
\begin{tikzpicture}
  \begin{axis}[
    ybar,
    width=0.8\textwidth,
    height=0.5\textwidth,
    symbolic x coords={Linear, Polynomial, Neural Net},
    xtick=data,
    ylabel={Accuracy (\%)},
    ymin=0, ymax=100,
    nodes near coords,
    enlargelimits=0.2
  ]
  \addplot coordinates {
    (Linear, 78) (Polynomial, 85) (Neural Net, 92)
  };
  \end{axis}
\end{tikzpicture}
\end{center}
\end{frame}

\begin{frame}{Results Table}
  \begin{center}
  \begin{tabular}{lccc}
    \toprule
    \textbf{Model} & \textbf{Accuracy} & \textbf{Training Time} & \textbf{Complexity} \\
    \midrule
    Linear Regression & 78\% & 0.1s & Low \\
    Polynomial Regression & 85\% & 0.3s & Medium \\
    Neural Network & 92\% & 15.2s & High \\
    \bottomrule
  \end{tabular}
  \end{center}

  \vspace{1em}

  \only<2>{
    \textbf{Key insight:} Neural networks achieve highest accuracy but require more computational resources.
  }
\end{frame}

% Section 5
\section{Conclusion}

\begin{frame}{Summary}
  \textbf{What we covered:}

  \begin{enumerate}
    \item<1-> Machine learning fundamentals
    \item<2-> Mathematical foundations
    \item<3-> Practical implementation
    \item<4-> Performance comparison
  \end{enumerate}

  \vspace{1em}

  \only<5>{
    \begin{alertblock}{Next Steps}
      Try implementing these algorithms on your own datasets!
    \end{alertblock}
  }
\end{frame}

\begin{frame}[plain]
  \vfill
  \centering
  \Large
  \textbf{Thank You!}

  \vspace{1em}

  \normalsize
  Questions?

  \vspace{1em}

  \small
  jane.smith@university.edu
  \vfill
\end{frame}

% Backup slides
\appendix

\begin{frame}[noframenumbering]{Backup: Advanced Topics}
  Additional material available upon request:
  \begin{itemize}
    \item Deep learning architectures
    \item Hyperparameter tuning
    \item Cross-validation strategies
    \item Model deployment
  \end{itemize}
\end{frame}

\end{document}
```

---

## 13. Common Pitfalls

### 1. Missing [fragile] for Code

**Problem:** Compilation errors when including verbatim/code content.

```latex
% WRONG - will fail
\begin{frame}{Code}
\begin{verbatim}
code here
\end{verbatim}
\end{frame}

% CORRECT
\begin{frame}[fragile]{Code}
\begin{verbatim}
code here
\end{verbatim}
\end{frame}
```

### 2. Using \newpage Instead of New Frames

**Problem:** `\newpage` doesn't work in Beamer.

```latex
% WRONG
\begin{frame}{First}
Content
\newpage
More content
\end{frame}

% CORRECT
\begin{frame}{First}
Content
\end{frame}

\begin{frame}{Second}
More content
\end{frame}
```

### 3. Tables Don't Auto-Resize

**Problem:** Large tables overflow the slide.

```latex
% WRONG - table may overflow
\begin{frame}{Large Table}
\begin{tabular}{lcccccc}
% ... many columns ...
\end{tabular}
\end{frame}

% CORRECT - manually resize
\begin{frame}{Large Table}
\resizebox{\textwidth}{!}{
  \begin{tabular}{lcccccc}
  % ... many columns ...
  \end{tabular}
}
\end{frame}

% ALTERNATIVE - scale box
\begin{frame}{Large Table}
\scalebox{0.8}{
  \begin{tabular}{lcccccc}
  % ... many columns ...
  \end{tabular}
}
\end{frame}
```

### 4. Overlay Specification Errors

**Problem:** Incorrect overlay syntax.

```latex
% WRONG
\begin{frame}{Items}
\begin{itemize}
  \item<1> First  % Missing dash
  \item<2> Second
\end{itemize}
\end{frame}

% CORRECT
\begin{frame}{Items}
\begin{itemize}
  \item<1-> First
  \item<2-> Second
\end{itemize}
\end{frame}
```

### 5. Beamer Redefines Environments

**Problem:** Some standard LaTeX environments behave differently.

```latex
% figure environment doesn't float in Beamer
\begin{frame}{Image}
  % Don't use \begin{figure}[h] or [t]
  \begin{figure}  % No placement specifier needed
    \includegraphics{image.png}
    \caption{My image}
  \end{figure}
\end{frame}
```

### 6. Forgetting to Load Required Packages

**Problem:** Missing package for special features.

```latex
% For code highlighting
\usepackage{listings}  % or minted

% For tables
\usepackage{booktabs}

% For math
\usepackage{amsmath,amssymb}

% For diagrams
\usepackage{tikz}
\usepackage{pgfplots}

% For better fonts
\usepackage[T1]{fontenc}
```

### 7. Minted Without -shell-escape

**Problem:** Minted requires special compilation flag.

```bash
# WRONG
pdflatex presentation.tex

# CORRECT
pdflatex -shell-escape presentation.tex

# Or with latexmk
latexmk -pdf -shell-escape presentation.tex
```

### 8. Too Much Content Per Slide

**Problem:** Slides become cluttered and unreadable.

**Solution:** Follow the 6×6 rule (maximum 6 bullet points, 6 words each) or use multiple slides.

### 9. Inconsistent Overlay Numbering

**Problem:** Overlays don't align as expected.

```latex
% WRONG - numbers don't match
\begin{frame}{Misaligned}
  \only<1>{First}
  \only<3>{Third}  % Skipped 2!
  \only<2>{Second}
\end{frame}

% CORRECT - sequential
\begin{frame}{Aligned}
  \only<1>{First}
  \only<2>{Second}
  \only<3>{Third}
\end{frame}
```

### 10. Not Testing in Presentation Mode

**Problem:** What looks good in PDF viewer may not work in full-screen mode.

**Solution:** Always test with actual presentation software and projector if possible.

---

## Quick Reference Card

```latex
% Document class
\documentclass[aspectratio=169]{beamer}

% Basic frame
\begin{frame}{Title}
  Content
\end{frame}

% Frame options
[fragile]            % For code
[plain]              % No header/footer
[noframenumbering]   % Don't count
[allowframebreaks]   % Auto-split
[t]                  % Top-align

% Overlays
\pause                      % Sequential reveal
\onslide<2->{text}         % Show from slide 2
\only<1-3>{text}           % Show on slides 1-3
\alert<2>{text}            % Highlight on slide 2
\begin{itemize}[<+->]      % Reveal items sequentially

% Blocks
\begin{block}{Title}       % Normal block
\begin{alertblock}{Title}  % Alert block
\begin{exampleblock}{Title}% Example block

% Columns
\begin{columns}
\begin{column}{0.5\textwidth}
\end{column}
\end{columns}

% Code
\begin{frame}[fragile]
\begin{verbatim}...\end{verbatim}
\begin{lstlisting}...\end{lstlisting}
\begin{minted}{python}...\end{minted}

% Bibliography
\begin{frame}[allowframebreaks]{References}
  \bibliography{refs}
\end{frame}

% Handout
\documentclass[handout]{beamer}
\pgfpagesuselayout{4 on 1}[a4paper,landscape]
```

---

**Total guide size:** ~15KB of practical Beamer content covering all essential topics for creating professional LaTeX presentations.

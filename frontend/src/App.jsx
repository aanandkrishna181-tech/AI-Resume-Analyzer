
import { useState } from "react";
import { jsPDF } from "jspdf";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "https://ai-resume-analyzer-api-dwce.onrender.com";

function App() {
  const [file, setFile] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [jobDescription, setJobDescription] = useState("");
  const [jobMatch, setJobMatch] = useState(null);
  const [loading, setLoading] = useState(false);
  const [matching, setMatching] = useState(false);
  const [error, setError] = useState("");

  const uploadResume = async () => {
    if (!file) {
      setError("Please select a resume first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    setError("");
    setAnalysis(null);
    setJobMatch(null);

    try {
      const response = await fetch(
        `${API_URL}/api/upload-resume`,
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Analysis failed");
      }

      setAnalysis(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const matchJob = async () => {
    if (!analysis) {
      setError("Please analyze your resume first.");
      return;
    }

    if (!jobDescription.trim()) {
      setError("Please enter a job description.");
      return;
    }

    setMatching(true);
    setError("");
    setJobMatch(null);

    try {
      const response = await fetch(
        `${API_URL}/api/match-job`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            resume_text: analysis.extracted_text,
            job_description: jobDescription
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Job matching failed");
      }

      setJobMatch(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setMatching(false);
    }
  };

  const getPercent = (value) =>
    Math.min(100, Math.max(0, Number(value) || 0));

  // Professional PDF report generator
  const downloadPDF = () => {
    if (!analysis) {
      setError("Please analyze your resume first.");
      return;
    }

    const doc = new jsPDF();
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 18;
    const contentWidth = pageWidth - margin * 2;

    let y = 20;

    const addPageIfNeeded = (needed = 12) => {
      if (y + needed > pageHeight - 20) {
        doc.addPage();
        y = 22;
      }
    };

    const addHeading = (heading) => {
      addPageIfNeeded(18);

      doc.setFillColor(37, 99, 235);
      doc.roundedRect(margin, y - 5, contentWidth, 11, 2, 2, "F");

      doc.setTextColor(255, 255, 255);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(11);
      doc.text(heading, margin + 4, y + 2);

      y += 16;
      doc.setTextColor(35, 45, 60);
    };

    const addText = (label, value) => {
      doc.setFont("helvetica", "normal");
      doc.setFontSize(10);

      const lines = doc.splitTextToSize(
        `${label}${value || "Not detected"}`,
        contentWidth - 4
      );

      addPageIfNeeded(lines.length * 6 + 4);

      doc.text(lines, margin + 2, y);
      y += lines.length * 6 + 3;
    };

    const addSkillList = (heading, skills) => {
      addHeading(heading);

      const value = Array.isArray(skills) && skills.length
        ? skills.join(", ")
        : "None detected";

      addText("", value);
    };

    // Blue report header
    doc.setFillColor(30, 64, 175);
    doc.rect(0, 0, pageWidth, 43, "F");

    doc.setTextColor(255, 255, 255);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(21);
    doc.text("AI RESUME ANALYZER", margin, 19);

    doc.setFont("helvetica", "normal");
    doc.setFontSize(10);
    doc.text(
      "Professional Resume Analysis and Job Matching Report",
      margin,
      29
    );

    y = 55;
    doc.setTextColor(35, 45, 60);

    // Resume details
    addHeading("RESUME DETAILS");

    addText("Filename: ", analysis.filename);
    addText(
      "Skills Detected: ",
      analysis.analysis.total_skills
    );
    addText(
      "Characters Extracted: ",
      analysis.character_count
    );

    // Contact information
    addHeading("CONTACT INFORMATION");

    addText(
      "Email: ",
      analysis.analysis.email || "Not detected"
    );

    addText(
      "Phone: ",
      analysis.analysis.phone || "Not detected"
    );

    // Skills
    addSkillList(
      "TECHNICAL SKILLS",
      analysis.analysis.skills
    );

    // Education
    addSkillList(
      "EDUCATION",
      analysis.analysis.education
    );

    // Experience
    addHeading("EXPERIENCE");
    addText(
      "",
      analysis.analysis.experience || "Not detected"
    );

    // Job matching section
    if (jobMatch) {
      addHeading("JOB MATCH REPORT");

      // Overall score card
      addPageIfNeeded(38);

      doc.setFillColor(239, 246, 255);
      doc.roundedRect(
        margin,
        y - 4,
        contentWidth,
        30,
        3,
        3,
        "F"
      );

      doc.setTextColor(30, 64, 175);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(17);

      doc.text(
        `${getPercent(jobMatch.match_percentage)}%`,
        margin + 7,
        y + 9
      );

      doc.setFontSize(10);
      doc.text("OVERALL RESUME MATCH", margin + 7, y + 19);

      y += 37;

      doc.setTextColor(35, 45, 60);

      // Individual match scores
      const scores = [
        {
          label: "Skill Match",
          value: getPercent(jobMatch.skill_match_percentage)
        },
        {
          label: "Text Similarity",
          value: getPercent(jobMatch.text_similarity_percentage)
        }
      ];

      scores.forEach((item) => {
        addPageIfNeeded(17);

        doc.setFont("helvetica", "bold");
        doc.setFontSize(10);
        doc.text(item.label, margin + 2, y);

        doc.text(
          `${item.value}%`,
          pageWidth - margin - 2,
          y,
          { align: "right" }
        );

        y += 4;

        doc.setFillColor(226, 232, 240);
        doc.roundedRect(
          margin + 2,
          y,
          contentWidth - 4,
          4,
          2,
          2,
          "F"
        );

        doc.setFillColor(37, 99, 235);
        doc.roundedRect(
          margin + 2,
          y,
          Math.max(0.5, (contentWidth - 4) * item.value / 100),
          4,
          2,
          2,
          "F"
        );

        y += 12;
      });

      addSkillList(
        "MATCHED SKILLS",
        jobMatch.matched_skills
      );

      addSkillList(
        "MISSING SKILLS",
        jobMatch.missing_skills
      );
    }

    // Footer on every page
    const pageCount = doc.internal.getNumberOfPages();

    for (let page = 1; page <= pageCount; page++) {
      doc.setPage(page);

      doc.setDrawColor(220, 226, 235);
      doc.line(
        margin,
        pageHeight - 14,
        pageWidth - margin,
        pageHeight - 14
      );

      doc.setFont("helvetica", "normal");
      doc.setFontSize(8);
      doc.setTextColor(120, 130, 145);

      doc.text(
        "Generated by AI Resume Analyzer",
        margin,
        pageHeight - 8
      );

      doc.text(
        `Page ${page} of ${pageCount}`,
        pageWidth - margin,
        pageHeight - 8,
        { align: "right" }
      );
    }

    doc.save("AI-Resume-Analysis-Report.pdf");
  };

  return (
    <div className="app">
      <header>
        <h1>AI Resume Analyzer</h1>
        <p>Intelligent Resume Analysis and Job Matching System</p>
      </header>

      <section className="upload-box">
        <h2>Upload Your Resume</h2>
        <p>Supported formats: PDF and DOCX (maximum 5 MB)</p>

        <input
          type="file"
          accept=".pdf,.docx"
          onChange={(e) => {
            setFile(e.target.files[0] || null);
            setAnalysis(null);
            setJobMatch(null);
            setError("");
          }}
        />

        {file && <p>Selected file: {file.name}</p>}

        <button onClick={uploadResume} disabled={loading}>
          {loading ? "Analyzing Resume..." : "Analyze Resume"}
        </button>

        {error && <p className="error">{error}</p>}
      </section>

      {analysis && (
        <section className="analysis-box">
          <h2>Resume Analysis Report</h2>

          <p>
            <strong>Filename:</strong> {analysis.filename}
          </p>

          <div className="stats">
            <div className="stat-card">
              <h3>{analysis.analysis.total_skills}</h3>
              <p>Skills Detected</p>
            </div>

            <div className="stat-card">
              <h3>{analysis.character_count}</h3>
              <p>Characters Extracted</p>
            </div>
          </div>

          <h3>Contact Information</h3>
          <p>Email: {analysis.analysis.email}</p>
          <p>Phone: {analysis.analysis.phone}</p>

          <h3>Technical Skills</h3>

          <div className="skills">
            {analysis.analysis.skills.length > 0 ? (
              analysis.analysis.skills.map((skill) => (
                <span key={skill} className="skill">
                  {skill}
                </span>
              ))
            ) : (
              <p>No predefined skills detected.</p>
            )}
          </div>

          <h3>Education</h3>

          {analysis.analysis.education.length > 0 ? (
            <ul>
              {analysis.analysis.education.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <p>Education details not detected.</p>
          )}

          <h3>Experience</h3>
          <p>{analysis.analysis.experience}</p>

          {analysis.ats && (
            <>
              <h3>ATS Compatibility</h3>
              <div className="progress-item">
                <div className="progress-heading">
                  <span>ATS Score</span>
                  <strong>{analysis.ats.score}%</strong>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill skill-progress"
                    style={{ width: `${getPercent(analysis.ats.score)}%` }}
                  />
                </div>
              </div>
              <ul>
                {analysis.ats.checks.map((item) => (
                  <li key={item.name}>
                    {item.passed ? "Pass" : "Fix"}: {item.name}
                    {!item.passed && item.tip ? " - " + item.tip : ""}
                  </li>
                ))}
              </ul>
            </>
          )}

          <details>
            <summary>View Extracted Resume Text</summary>
            <pre>{analysis.extracted_text}</pre>
          </details>

          <button onClick={downloadPDF}>
            Download Professional PDF Report
          </button>
        </section>
      )}

      {analysis && (
        <section className="upload-box">
          <h2>Job Description Matching</h2>
          <p>
            Paste the job description below to check your resume compatibility.
          </p>

          <textarea
            rows="8"
            placeholder="Paste the job description here..."
            value={jobDescription}
            onChange={(e) => {
              setJobDescription(e.target.value);
              setJobMatch(null);
            }}
          />

          <button onClick={matchJob} disabled={matching}>
            {matching ? "Matching..." : "Match My Resume"}
          </button>

          {error && <p className="error">{error}</p>}
        </section>
      )}

      {jobMatch && (
        <section className="analysis-box match-report">
          <h2>Job Match Report</h2>

          <div className="match-score-card">
            <div
              className="score-circle"
              style={{
                "--score": `${getPercent(jobMatch.match_percentage)}%`
              }}
            >
              <div className="score-inner">
                <strong>{jobMatch.match_percentage}%</strong>
                <span>Overall Match</span>
              </div>
            </div>

            <h3>Your Resume Compatibility</h3>
            <p>
              Here is how your resume compares with this job description.
            </p>
          </div>

          <h3>Match Performance</h3>

          <div className="progress-item">
            <div className="progress-heading">
              <span>Skill Match</span>
              <strong>{jobMatch.skill_match_percentage}%</strong>
            </div>

            <div className="progress-track">
              <div
                className="progress-fill skill-progress"
                style={{
                  width: `${getPercent(jobMatch.skill_match_percentage)}%`
                }}
              />
            </div>
          </div>

          <div className="progress-item">
            <div className="progress-heading">
              <span>Text Similarity</span>
              <strong>{jobMatch.text_similarity_percentage}%</strong>
            </div>

            <div className="progress-track">
              <div
                className="progress-fill text-progress"
                style={{
                  width: `${getPercent(jobMatch.text_similarity_percentage)}%`
                }}
              />
            </div>
          </div>

          <h3>Matched Skills</h3>

          <div className="skills">
            {jobMatch.matched_skills.length > 0 ? (
              jobMatch.matched_skills.map((skill) => (
                <span key={skill} className="skill">
                  ✓ {skill}
                </span>
              ))
            ) : (
              <p>No matching skills found.</p>
            )}
          </div>

          <h3>Missing Skills</h3>

          <div className="skills">
            {jobMatch.missing_skills.length > 0 ? (
              jobMatch.missing_skills.map((skill) => (
                <span key={skill} className="skill missing-skill">
                  + {skill}
                </span>
              ))
            ) : (
              <p>No missing predefined skills detected.</p>
            )}
          </div>

          {jobMatch.keyword_gaps && jobMatch.keyword_gaps.length > 0 && (
            <>
              <h3>Keywords To Add</h3>
              <div className="skills">
                {jobMatch.keyword_gaps.map((word) => (
                  <span key={word} className="skill missing-skill">
                    {word}
                  </span>
                ))}
              </div>
            </>
          )}

          <p className="match-note">
            Tip: Consider developing the missing skills to improve your
            compatibility with this job.
          </p>

          <button onClick={downloadPDF}>
            Download Complete PDF Report
          </button>
        </section>
      )}
    </div>
  );
}

export default App;

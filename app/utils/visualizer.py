import matplotlib.pyplot as plt
import numpy as np
import io
import base64
from typing import Dict

def generate_radar_chart(scores: Dict[str, float]) -> str:
    """Generates a Radar Chart for scores and returns it as a base64 string."""
    labels = ['Code Quality', 'Architecture', 'Behavior', 'Authenticity', 'Patterns']
    # Mapping keys to labels
    data_map = {
        'code_quality_score': scores.get('code_quality', 0),
        'architecture_score': scores.get('architecture', 0),
        'behavior_score': scores.get('behavior', 0),
        'authenticity_score': scores.get('authenticity', 0),
        'pattern_score': scores.get('patterns', 0)
    }
    # Handling different possible key names
    values = [
        scores.get('code_quality', scores.get('code_quality_score', 0)),
        scores.get('architecture', scores.get('architecture_score', 0)),
        scores.get('behavior', scores.get('behavior_score', 0)),
        scores.get('authenticity', scores.get('authenticity_score', 0)),
        scores.get('patterns', scores.get('pattern_score', 0))
    ]
    
    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    values += values[:1]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    
    # Set background and grid colors for light mode
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    
    ax.plot(angles, values, color='#2563eb', linewidth=2)
    ax.fill(angles, values, color='#2563eb', alpha=0.1)
    
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    
    plt.xticks(angles[:-1], labels, color='#475569', size=10)
    
    ax.set_rlabel_position(0)
    plt.yticks([20, 40, 60, 80, 100], ["20", "40", "60", "80", "100"], color="#94a3b8", size=8)
    plt.ylim(0, 100)
    
    ax.grid(color='#e2e8f0', linestyle='-', linewidth=0.5)
    ax.spines['polar'].set_visible(False)

    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=100, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

def generate_doughnut_chart(lang_data: Dict[str, int]) -> str:
    """Generates a Doughnut Chart for languages and returns it as a base64 string."""
    if not lang_data:
        lang_data = {"Unknown": 1}
        
    labels = list(lang_data.keys())[:8]
    values = [lang_data[l] for l in labels]
    
    # Professional colors
    colors = ['#2563eb', '#7c3aed', '#db2777', '#ea580c', '#ca8a04', '#16a34a', '#0891b2', '#475569']
    
    fig, ax = plt.subplots(figsize=(6, 6))
    fig.patch.set_facecolor('white')
    
    wedges, texts = ax.pie(
        values, 
        labels=None, 
        colors=colors[:len(labels)],
        startangle=90, 
        counterclock=False,
        wedgeprops=dict(width=0.4, edgecolor='white')
    )
    
    # Add a legend
    ax.legend(
        wedges, labels,
        title="Languages",
        loc="center left",
        bbox_to_anchor=(1, 0, 0.5, 1),
        fontsize=9,
        frameon=False
    )
    
    plt.axis('equal')
    
    # Save to buffer
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=100, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

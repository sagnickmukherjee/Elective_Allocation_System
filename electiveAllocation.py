import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import sys

class ElectiveAllocationSystem:
    def __init__(self):  # <-- Fixed constructor name from _init_ to __init__
        self.students = []
        self.subjects = []
        self.pref_matrix = []
        self.cgpa = []
        self.subj_cap = {}
        
    def read_excel_data(self, file_path: str):
        """Read data from Excel file"""
        try:
            # Read students
            df_s = pd.read_excel(file_path, sheet_name='Students')
            self.students = df_s['StudentID'].tolist()
            self.cgpa = df_s['CGPA'].tolist()
            
            # Read subjects
            df_subj = pd.read_excel(file_path, sheet_name='Subjects')
            self.subjects = df_subj['SubjectID'].tolist()
            
            for _, row in df_subj.iterrows():
                self.subj_cap[row['SubjectID']] = {
                    'min': row['MinCapacity'],
                    'max': row['MaxCapacity'],
                    'name': row['SubjectName']
                }
            
            # Read preferences
            df_p = pd.read_excel(file_path, sheet_name='Preferences')
            
            self.pref_matrix = []
            for _, row in df_p.iterrows():
                prefs = []
                for subj in self.subjects:
                    col = f"{subj}_Rank"
                    if col in df_p.columns:
                        prefs.append(int(row[col]))
                    else:
                        prefs.append(len(self.subjects))
                self.pref_matrix.append(prefs)
            
            print(f"Loaded: {len(self.students)} students, {len(self.subjects)} subjects")
            
        except Exception as e:
            print(f"Error reading Excel: {e}")
            sys.exit(1)
    
    def calc_happiness(self, rank: int, total: int) -> int:
        """Calculate happiness based on rank"""
        return total - rank + 1
    
    def create_priority_order(self) -> List[Tuple[int, int, float]]:
        """Create priority order based on CGPA and preferences"""
        priorities = []
        
        for i, _ in enumerate(self.students):
            for j, _ in enumerate(self.subjects):
                rank = self.pref_matrix[i][j]
                happiness = self.calc_happiness(rank, len(self.subjects))
                score = (self.cgpa[i] * 0.7) + (happiness * 0.3)
                priorities.append((i, j, score))
        
        priorities.sort(key=lambda x: x[2], reverse=True)
        return priorities
    
    def allocate_subjects(self) -> Dict:
        """Allocate subjects using greedy approach"""
        alloc = {}
        subj_count = {j: 0 for j in range(len(self.subjects))}
        allocated = set()
        
        priorities = self.create_priority_order()
        
        # Greedy allocation
        for s_idx, subj_idx, _ in priorities:
            if s_idx in allocated:
                continue
            
            subj_id = self.subjects[subj_idx]
            max_cap = self.subj_cap[subj_id]['max']
            
            if subj_count[subj_idx] < max_cap:
                alloc[s_idx] = subj_idx
                subj_count[subj_idx] += 1
                allocated.add(s_idx)
        
        # Handle unallocated students
        unalloc = [i for i in range(len(self.students)) if i not in allocated]
        
        # Satisfy minimum capacity
        for subj_idx, count in subj_count.items():
            subj_id = self.subjects[subj_idx]
            min_cap = self.subj_cap[subj_id]['min']
            
            if count < min_cap and unalloc:
                needed = min_cap - count
                for _ in range(min(needed, len(unalloc))):
                    s_idx = unalloc.pop(0)
                    alloc[s_idx] = subj_idx
                    subj_count[subj_idx] += 1
        
        return {'allocation': alloc, 'subject_count': subj_count, 'unallocated': unalloc}
    
    def calc_total_happiness(self, result: Dict) -> int:
        """Calculate total happiness"""
        total = 0
        for s_idx, subj_idx in result['allocation'].items():
            rank = self.pref_matrix[s_idx][subj_idx]
            total += self.calc_happiness(rank, len(self.subjects))
        return total
    
    def generate_report(self, result: Dict) -> str:
        """Generate allocation report"""
        r = []
        r.append("ELECTIVE ALLOCATION REPORT")
        r.append("=" * 40)
        
        # Summary
        total_s = len(self.students)
        alloc_s = len(result['allocation'])
        unalloc_s = len(result['unallocated'])
        total_h = self.calc_total_happiness(result)
        
        r.append(f"Total Students: {total_s}")
        r.append(f"Allocated: {alloc_s}")
        r.append(f"Unallocated: {unalloc_s}")
        r.append(f"Total Happiness: {total_h}")
        if alloc_s > 0:
            r.append(f"Avg Happiness: {total_h / alloc_s:.2f}")
        r.append("")
        
        # Subject allocation
        r.append("SUBJECT ALLOCATION:")
        for j, subj_id in enumerate(self.subjects):
            count = result['subject_count'][j]
            cap = self.subj_cap[subj_id]
            status = "✓" if cap['min'] <= count <= cap['max'] else "✗"
            r.append(f"{status} {cap['name']}: {count} ({cap['min']}-{cap['max']})")
        r.append("")
        
        # Student allocation
        r.append("STUDENT ALLOCATION:")
        s_pairs = [(i, self.cgpa[i]) for i in range(len(self.students))]
        s_pairs.sort(key=lambda x: x[1], reverse=True)
        
        for s_idx, cgpa in s_pairs:
            s_id = self.students[s_idx]
            if s_idx in result['allocation']:
                subj_idx = result['allocation'][s_idx]
                subj_id = self.subjects[subj_idx]
                subj_name = self.subj_cap[subj_id]['name']
                rank = self.pref_matrix[s_idx][subj_idx]
                happiness = self.calc_happiness(rank, len(self.subjects))
                r.append(f"{s_id} (CGPA:{cgpa:.2f}) -> {subj_name} (Rank:{rank}, Happy:{happiness})")
            else:
                r.append(f"{s_id} (CGPA:{cgpa:.2f}) -> UNALLOCATED")
        
        return "\n".join(r)
    
    def save_results(self, result: Dict, output: str):
        """Save results to file"""
        report = self.generate_report(result)
        try:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"Results saved to: {output}")
        except Exception as e:
            print(f"Error saving: {e}")

def main():
    allocator = ElectiveAllocationSystem()
    excel_file = "student_data.xlsx"
    output_file = "allocation_results.txt"
    
    try:
        print("Reading Excel data...")
        allocator.read_excel_data(excel_file)
        
        print("Allocating subjects...")
        result = allocator.allocate_subjects()
        
        print("Generating report...")
        allocator.save_results(result, output_file)
        
        total_h = allocator.calc_total_happiness(result)
        alloc_count = len(result['allocation'])
        print(f"Completed! Allocated: {alloc_count}, Happiness: {total_h}")
    except FileNotFoundError:
        print(f"Excel file '{excel_file}' not found.")
        print("Required sheets: Students, Subjects, Preferences")
    except Exception as e:
        print(f"Error: {e}")

# Fixed main entry point
if __name__ == "__main__":
    main()
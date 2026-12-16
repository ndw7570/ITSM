package badfixture;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.ManyToOne;

import com.interxlab.frame.sample.entity.Category;

@Entity
public class Orphan {

    @Id
    private Long id;

    @ManyToOne
    private Category category;
}
